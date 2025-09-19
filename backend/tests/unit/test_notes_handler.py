
import os
import json
import boto3 
from moto import mock_dynamodb, mock_s3   # <- updated imports
from src_backend import notes_handler

@mock_dynamodb
@mock_s3
def test_post_get_patch_delete_note():
    # create resources
    ddb = boto3.resource("dynamodb", region_name="us-east-1")
    ddb.create_table(
        TableName="NotesTable",
        KeySchema=[{"AttributeName":"id","KeyType":"HASH"}],
        AttributeDefinitions=[{"AttributeName":"id","AttributeType":"S"}],
        BillingMode="PAY_PER_REQUEST"
    )
    s3 = boto3.client("s3", region_name="us-east-1")
    s3.create_bucket(Bucket="attachments-bucket")

    # set env
    os.environ["NOTES_TABLE"] = "NotesTable"
    os.environ["ATTACHMENTS_BUCKET"] = "attachments-bucket"

    # POST create
    event = {"httpMethod":"POST", "resource":"/api/notes", "body": json.dumps({"title":"x","body":"y"})}
    resp = notes_handler.lambda_handler(event, None)
    assert resp["statusCode"] == 201
    created = json.loads(resp["body"])
    assert created["title"] == "x"
    assert created["demo"] == "Group2-Lovable"
    nid = created["id"]

    # GET note
    event_get = {"httpMethod":"GET", "resource":"/api/notes/{id}", "pathParameters": {"id": nid}}
    resp2 = notes_handler.lambda_handler(event_get, None)
    assert resp2["statusCode"] == 200
    got = json.loads(resp2["body"])
    assert got["id"] == nid

    # PATCH note
    event_patch = {"httpMethod":"PATCH", "resource":"/api/notes/{id}", "pathParameters":{"id":nid}, "body": json.dumps({"title":"changed"})}
    resp3 = notes_handler.lambda_handler(event_patch, None)
    assert resp3["statusCode"] == 200
    updated = json.loads(resp3["body"])
    assert updated["title"] == "changed"

    # DELETE
    event_del = {"httpMethod":"DELETE", "resource":"/api/notes/{id}", "pathParameters":{"id":nid}}
    resp4 = notes_handler.lambda_handler(event_del, None)
    # lambda returns 204 with empty body — accept both 204 and 200 for safety
    assert resp4["statusCode"] in (200, 204)
