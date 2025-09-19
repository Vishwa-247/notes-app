# backend/src_backend/notes_handler.py
"""
Lambda handler for Notes app (serverless-ready).
Matches frontend contract exactly:
- POST   /api/notes
- GET    /api/notes
- GET    /api/notes/{id}
- PATCH  /api/notes/{id}
- DELETE /api/notes/{id}
- POST   /api/notes/{id}/presign

This file reads environment variables dynamically inside helpers so tests that set
os.environ at runtime (moto) work correctly.
"""
import os
import json
import uuid
from datetime import datetime
from typing import Any, Dict, Optional

try:
    import boto3
    from botocore.exceptions import ClientError
except Exception:
    boto3 = None
    ClientError = Exception

# Note: we intentionally DO NOT read NOTES_TABLE / ATTACHMENTS_BUCKET once at import time.
# Instead we read them inside functions so tests that set os.environ() during runtime are honored.


def _env(varname: str, default: Optional[str] = None) -> Optional[str]:
    return os.getenv(varname, default)


def _table():
    NOTES_TABLE = _env("NOTES_TABLE")
    AWS_REGION = _env("AWS_REGION", "us-east-1")
    if not NOTES_TABLE or not boto3:
        return None
    ddb = boto3.resource("dynamodb", region_name=AWS_REGION)
    return ddb.Table(NOTES_TABLE)


def _s3():
    ATTACHMENTS_BUCKET = _env("ATTACHMENTS_BUCKET")
    AWS_REGION = _env("AWS_REGION", "us-east-1")
    if not ATTACHMENTS_BUCKET or not boto3:
        return None
    return boto3.client("s3", region_name=AWS_REGION)


def _json_resp(status: int, body: Any):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",  # for demo; lock down in prod
            "Access-Control-Allow-Headers": "Content-Type,Authorization",
            "Access-Control-Allow-Methods": "OPTIONS,GET,POST,PATCH,DELETE"
        },
        "body": json.dumps(body)
    }


def _parse_body(event) -> Dict:
    body = {}
    if event.get("body"):
        try:
            body = json.loads(event["body"]) if isinstance(event["body"], str) else event["body"]
        except Exception:
            # invalid json: caller should handle 400
            body = {}
    return body


def _generate_presigned_put(s3_client, key: str, content_type: str, expires=300):
    return s3_client.generate_presigned_url(
        ClientMethod="put_object",
        Params={"Bucket": _env("ATTACHMENTS_BUCKET"), "Key": key, "ContentType": content_type},
        ExpiresIn=expires,
    )


def lambda_handler(event, context):
    """
    Entrypoint for Lambda/API Gateway proxy integration.
    Expects API Gateway to pass: httpMethod, resource/path, pathParameters.
    """
    print(f"Event received: {json.dumps(event)}")
    
    method = event.get("httpMethod", "")
    # resource could be "/api/notes" or "/notes" or "/api/notes/{id}" or "/notes/{id}"
    resource = event.get("resource") or event.get("path") or ""
    path_params = event.get("pathParameters") or {}
    table = _table()
    s3 = _s3()

    body = _parse_body(event)
    
    print(f"Method: {method}, Resource: {resource}, Path Params: {path_params}")

    # POST /api/notes or /notes -> create note
    if method == "POST" and (resource.endswith("/api/notes") or resource.endswith("/notes")):
        note_id = str(uuid.uuid4())
        item = {
            "id": note_id,
            "title": body.get("title", ""),
            "body": body.get("body", ""),
            "createdAt": datetime.utcnow().isoformat(),
            
        }
        if body.get("attachmentKey"):
            item["attachmentKey"] = body.get("attachmentKey")
        if table:
            table.put_item(Item=item)
        return _json_resp(201, item)

    # GET /api/notes or /notes (list)
    if method == "GET" and (resource.endswith("/api/notes") or resource.endswith("/notes")):
        if table:
            resp = table.scan(Limit=100)
            items = resp.get("Items", [])
        else:
            items = []
        return _json_resp(200, {"items": items})

    # operations for a specific note id
    note_id = path_params.get("id") or path_params.get("proxy")
    print(f"Extracted note_id: {note_id}")

    # GET /api/notes/{id}
    if method == "GET" and note_id:
        if table:
            resp = table.get_item(Key={"id": note_id})
            item = resp.get("Item")
        else:
            item = None
        if not item:
            return _json_resp(404, {"message": "not found"})
        # add attachmentUrl if key exists
        if item.get("attachmentKey") and s3:
            try:
                item["attachmentUrl"] = s3.generate_presigned_url(
                    "get_object", Params={"Bucket": _env("ATTACHMENTS_BUCKET"), "Key": item["attachmentKey"]}, ExpiresIn=300
                )
            except Exception:
                item["attachmentUrl"] = None
        return _json_resp(200, item)

    # PATCH /api/notes/{id} -> update fields (title/body/attachmentKey)
    if method == "PATCH" and note_id:
        update_expr = []
        expr_attrs = {}
        allowed = ["title", "body", "attachmentKey"]
        for k in allowed:
            if k in body:
                placeholder = f":{k}"
                update_expr.append(f"{k} = {placeholder}")
                expr_attrs[placeholder] = body[k]
        if not update_expr:
            return _json_resp(400, {"message": "nothing to update"})
        if table:
            update_expression = "SET " + ", ".join(update_expr)
            try:
                table.update_item(
                    Key={"id": note_id},
                    UpdateExpression=update_expression,
                    ExpressionAttributeValues=expr_attrs,
                    ReturnValues="ALL_NEW",
                )
            except ClientError as e:
                return _json_resp(500, {"message": "dynamodb update error", "error": str(e)})
            # return updated item
            resp = table.get_item(Key={"id": note_id})
            item = resp.get("Item")
        else:
            item = {"id": note_id, **{k: body.get(k) for k in allowed}, "updatedAt": datetime.utcnow().isoformat()}
        return _json_resp(200, item)

    # DELETE /api/notes/{id}
    if method == "DELETE" and note_id:
        if table:
            try:
                table.delete_item(Key={"id": note_id})
            except ClientError as e:
                return _json_resp(500, {"message": "dynamodb delete error", "error": str(e)})
        return {"statusCode": 204, "headers": {"Access-Control-Allow-Origin": "*"}, "body": ""}

    # POST /api/notes/{id}/presign or /notes/{id}/presign
    if method == "POST" and (resource.endswith("/presign")) and note_id:
        filename = body.get("filename", "file")
        content_type = body.get("contentType", "application/octet-stream")
        key = f"{note_id}/{uuid.uuid4().hex}-{filename}"
        if s3:
            try:
                upload_url = _generate_presigned_put(s3, key, content_type)
            except Exception:
                upload_url = f"https://mock-upload/{key}"
        else:
            upload_url = f"https://mock-upload/{key}"
        return _json_resp(200, {"uploadUrl": upload_url, "key": key})

    # Options - CORS preflight
    if method == "OPTIONS":
        return {
            "statusCode": 200,
            "headers": {
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,Authorization",
                "Access-Control-Allow-Methods": "OPTIONS,GET,POST,PATCH,DELETE",
            },
            "body": "",
        }

    return _json_resp(405, {"message": "method not allowed"})
