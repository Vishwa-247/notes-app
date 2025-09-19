import pytest
import json
import boto3
import os
from moto import mock_dynamodb, mock_s3
from unittest.mock import patch, MagicMock

# Import the handler function
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src_backend'))
from notes_handler import lambda_handler


@pytest.fixture
def sample_event():
    """Sample API Gateway event for testing"""
    return {
        "httpMethod": "GET",
        "resource": "/api/notes",
        "path": "/api/notes",
        "queryStringParameters": None,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": None,
        "requestContext": {
            "requestId": "test-request-id",
            "stage": "test"
        }
    }


@pytest.fixture
def sample_context():
    """Sample Lambda context for testing"""
    context = MagicMock()
    context.function_name = "test-function"
    context.function_version = "1"
    context.invoked_function_arn = "arn:aws:lambda:us-east-1:123456789012:function:test-function"
    context.memory_limit_in_mb = 128
    context.remaining_time_in_millis = MagicMock(return_value=30000)
    context.aws_request_id = "test-request-id"
    return context


@pytest.fixture
def dynamodb_table():
    """Mock DynamoDB table for testing"""
    with mock_dynamodb():
        dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
        
        # Create table
        table = dynamodb.create_table(
            TableName='NotesTable',
            KeySchema=[
                {
                    'AttributeName': 'noteId',
                    'KeyType': 'HASH'
                }
            ],
            AttributeDefinitions=[
                {
                    'AttributeName': 'noteId',
                    'AttributeType': 'S'
                }
            ],
            BillingMode='PAY_PER_REQUEST'
        )
        
        # Wait for table to be created
        table.wait_until_exists()
        
        yield table


@pytest.fixture
def s3_bucket():
    """Mock S3 bucket for testing"""
    with mock_s3():
        s3 = boto3.client('s3', region_name='us-east-1')
        bucket_name = 'test-notes-bucket'
        s3.create_bucket(Bucket=bucket_name)
        yield bucket_name


class TestNotesHandler:
    """Test cases for the Notes Handler Lambda function"""

    @mock_dynamodb
    def test_get_all_notes_empty(self, sample_event, sample_context, dynamodb_table):
        """Test getting all notes when table is empty"""
        # Set environment variables
        os.environ['DYNAMODB_TABLE'] = 'NotesTable'
        os.environ['S3_BUCKET'] = 'test-bucket'
        
        sample_event['httpMethod'] = 'GET'
        sample_event['resource'] = '/api/notes'
        
        response = lambda_handler(sample_event, sample_context)
        
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['notes'] == []
        assert 'message' in body

    @mock_dynamodb
    def test_create_note_success(self, sample_event, sample_context, dynamodb_table):
        """Test creating a new note successfully"""
        os.environ['DYNAMODB_TABLE'] = 'NotesTable'
        os.environ['S3_BUCKET'] = 'test-bucket'
        
        note_data = {
            'title': 'Test Note',
            'content': 'This is a test note content'
        }
        
        sample_event['httpMethod'] = 'POST'
        sample_event['resource'] = '/api/notes'
        sample_event['body'] = json.dumps(note_data)
        
        response = lambda_handler(sample_event, sample_context)
        
        assert response['statusCode'] == 201
        body = json.loads(response['body'])
        assert 'noteId' in body
        assert body['title'] == note_data['title']
        assert body['content'] == note_data['content']
        assert 'createdAt' in body

    @mock_dynamodb
    def test_create_note_missing_data(self, sample_event, sample_context, dynamodb_table):
        """Test creating note with missing required data"""
        os.environ['DYNAMODB_TABLE'] = 'NotesTable'
        os.environ['S3_BUCKET'] = 'test-bucket'
        
        # Missing title
        note_data = {
            'content': 'This is a test note content'
        }
        
        sample_event['httpMethod'] = 'POST'
        sample_event['resource'] = '/api/notes'
        sample_event['body'] = json.dumps(note_data)
        
        response = lambda_handler(sample_event, sample_context)
        
        assert response['statusCode'] == 400
        body = json.loads(response['body'])
        assert 'error' in body

    @mock_dynamodb
    def test_get_specific_note(self, sample_event, sample_context, dynamodb_table):
        """Test getting a specific note by ID"""
        os.environ['DYNAMODB_TABLE'] = 'NotesTable'
        os.environ['S3_BUCKET'] = 'test-bucket'
        
        # First create a note
        note_id = 'test-note-123'
        dynamodb_table.put_item(
            Item={
                'noteId': note_id,
                'title': 'Test Note',
                'content': 'Test content',
                'createdAt': '2024-01-01T00:00:00Z'
            }
        )
        
        sample_event['httpMethod'] = 'GET'
        sample_event['resource'] = '/api/notes/{noteId}'
        sample_event['pathParameters'] = {'noteId': note_id}
        
        response = lambda_handler(sample_event, sample_context)
        
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['noteId'] == note_id
        assert body['title'] == 'Test Note'

    @mock_dynamodb
    def test_get_nonexistent_note(self, sample_event, sample_context, dynamodb_table):
        """Test getting a note that doesn't exist"""
        os.environ['DYNAMODB_TABLE'] = 'NotesTable'
        os.environ['S3_BUCKET'] = 'test-bucket'
        
        sample_event['httpMethod'] = 'GET'
        sample_event['resource'] = '/api/notes/{noteId}'
        sample_event['pathParameters'] = {'noteId': 'nonexistent-note'}
        
        response = lambda_handler(sample_event, sample_context)
        
        assert response['statusCode'] == 404
        body = json.loads(response['body'])
        assert 'error' in body

    @mock_dynamodb
    def test_update_note_success(self, sample_event, sample_context, dynamodb_table):
        """Test updating an existing note"""
        os.environ['DYNAMODB_TABLE'] = 'NotesTable'
        os.environ['S3_BUCKET'] = 'test-bucket'
        
        # First create a note
        note_id = 'test-note-123'
        dynamodb_table.put_item(
            Item={
                'noteId': note_id,
                'title': 'Original Title',
                'content': 'Original content',
                'createdAt': '2024-01-01T00:00:00Z'
            }
        )
        
        # Update data
        update_data = {
            'title': 'Updated Title',
            'content': 'Updated content'
        }
        
        sample_event['httpMethod'] = 'PUT'
        sample_event['resource'] = '/api/notes/{noteId}'
        sample_event['pathParameters'] = {'noteId': note_id}
        sample_event['body'] = json.dumps(update_data)
        
        response = lambda_handler(sample_event, sample_context)
        
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['title'] == 'Updated Title'
        assert body['content'] == 'Updated content'

    @mock_dynamodb
    def test_delete_note_success(self, sample_event, sample_context, dynamodb_table):
        """Test deleting an existing note"""
        os.environ['DYNAMODB_TABLE'] = 'NotesTable'
        os.environ['S3_BUCKET'] = 'test-bucket'
        
        # First create a note
        note_id = 'test-note-123'
        dynamodb_table.put_item(
            Item={
                'noteId': note_id,
                'title': 'Test Note',
                'content': 'Test content',
                'createdAt': '2024-01-01T00:00:00Z'
            }
        )
        
        sample_event['httpMethod'] = 'DELETE'
        sample_event['resource'] = '/api/notes/{noteId}'
        sample_event['pathParameters'] = {'noteId': note_id}
        
        response = lambda_handler(sample_event, sample_context)
        
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert 'message' in body

    def test_unsupported_method(self, sample_event, sample_context):
        """Test unsupported HTTP method"""
        os.environ['DYNAMODB_TABLE'] = 'NotesTable'
        os.environ['S3_BUCKET'] = 'test-bucket'
        
        sample_event['httpMethod'] = 'PATCH'
        sample_event['resource'] = '/api/notes'
        
        response = lambda_handler(sample_event, sample_context)
        
        assert response['statusCode'] == 405
        body = json.loads(response['body'])
        assert 'error' in body

    def test_cors_headers(self, sample_event, sample_context):
        """Test that CORS headers are present in response"""
        os.environ['DYNAMODB_TABLE'] = 'NotesTable'
        os.environ['S3_BUCKET'] = 'test-bucket'
        
        response = lambda_handler(sample_event, sample_context)
        
        assert 'Access-Control-Allow-Origin' in response['headers']
        assert 'Access-Control-Allow-Headers' in response['headers']
        assert 'Access-Control-Allow-Methods' in response['headers']

    @mock_s3
    def test_file_upload_endpoint(self, sample_event, sample_context, s3_bucket):
        """Test file upload presigned URL generation"""
        os.environ['DYNAMODB_TABLE'] = 'NotesTable'
        os.environ['S3_BUCKET'] = s3_bucket
        
        sample_event['httpMethod'] = 'POST'
        sample_event['resource'] = '/api/upload'
        sample_event['body'] = json.dumps({
            'fileName': 'test-file.txt',
            'fileType': 'text/plain'
        })
        
        response = lambda_handler(sample_event, sample_context)
        
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert 'uploadUrl' in body
        assert 'fileKey' in body

    def test_invalid_json_body(self, sample_event, sample_context):
        """Test handling invalid JSON in request body"""
        os.environ['DYNAMODB_TABLE'] = 'NotesTable'
        os.environ['S3_BUCKET'] = 'test-bucket'
        
        sample_event['httpMethod'] = 'POST'
        sample_event['resource'] = '/api/notes'
        sample_event['body'] = 'invalid json}'
        
        response = lambda_handler(sample_event, sample_context)
        
        assert response['statusCode'] == 400
        body = json.loads(response['body'])
        assert 'error' in body

    @patch('boto3.client')
    def test_dynamodb_error_handling(self, mock_boto_client, sample_event, sample_context):
        """Test handling DynamoDB errors"""
        # Mock DynamoDB client to raise an exception
        mock_dynamodb = MagicMock()
        mock_dynamodb.scan.side_effect = Exception("DynamoDB error")
        mock_boto_client.return_value = mock_dynamodb
        
        os.environ['DYNAMODB_TABLE'] = 'NotesTable'
        os.environ['S3_BUCKET'] = 'test-bucket'
        
        sample_event['httpMethod'] = 'GET'
        sample_event['resource'] = '/api/notes'
        
        response = lambda_handler(sample_event, sample_context)
        
        assert response['statusCode'] == 500
        body = json.loads(response['body'])
        assert 'error' in body

    def test_path_variations(self, sample_event, sample_context):
        """Test different path variations (with and without /api prefix)"""
        os.environ['DYNAMODB_TABLE'] = 'NotesTable'
        os.environ['S3_BUCKET'] = 'test-bucket'
        
        # Test /notes path (without /api prefix)
        sample_event['httpMethod'] = 'GET'
        sample_event['resource'] = '/notes'
        sample_event['path'] = '/notes'
        
        response = lambda_handler(sample_event, sample_context)
        
        assert response['statusCode'] == 200
        
        # Test /api/notes path
        sample_event['resource'] = '/api/notes'
        sample_event['path'] = '/api/notes'
        
        response = lambda_handler(sample_event, sample_context)
        
        assert response['statusCode'] == 200
