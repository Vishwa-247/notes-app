#!/usr/bin/env python3
"""
Local Development Setup Script for Notes App
This script sets up local development environment with database and S3 connectivity
"""

import os
import json
import boto3
import subprocess
import sys
from pathlib import Path


class LocalDevSetup:
    """Setup local development environment"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.aws_region = 'us-east-1'
        self.local_port = 8081
        
    def log(self, message, level="INFO"):
        """Log with level"""
        print(f"[{level}] {message}")

    def check_aws_credentials(self):
        """Check if AWS credentials are configured"""
        self.log("Checking AWS credentials...")
        
        try:
            # Try to get caller identity
            session = boto3.Session()
            sts = session.client('sts')
            identity = sts.get_caller_identity()
            
            self.log(f"✅ AWS credentials found for account: {identity['Account']}")
            self.log(f"   User/Role: {identity.get('Arn', 'Unknown')}")
            return True
            
        except Exception as e:
            self.log(f"❌ AWS credentials not configured: {str(e)}", "ERROR")
            self.log("Please run: aws configure", "ERROR")
            return False

    def check_dynamodb_connectivity(self):
        """Check DynamoDB connectivity"""
        self.log("Checking DynamoDB connectivity...")
        
        try:
            dynamodb = boto3.resource('dynamodb', region_name=self.aws_region)
            
            # Try to list tables
            tables = list(dynamodb.tables.all())
            table_names = [table.name for table in tables]
            
            self.log(f"✅ DynamoDB connection successful")
            self.log(f"   Available tables: {table_names}")
            
            # Check if our notes table exists
            notes_table_name = 'NotesTable'
            if notes_table_name in table_names:
                self.log(f"✅ Notes table '{notes_table_name}' found")
                return True
            else:
                self.log(f"⚠️  Notes table '{notes_table_name}' not found")
                return self.create_local_dynamodb_table()
                
        except Exception as e:
            self.log(f"❌ DynamoDB connection failed: {str(e)}", "ERROR")
            return False

    def create_local_dynamodb_table(self):
        """Create local DynamoDB table for development"""
        self.log("Creating local DynamoDB table...")
        
        try:
            dynamodb = boto3.resource('dynamodb', region_name=self.aws_region)
            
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
                BillingMode='PAY_PER_REQUEST',
                Tags=[
                    {
                        'Key': 'Environment',
                        'Value': 'local-development'
                    },
                    {
                        'Key': 'Application',
                        'Value': 'notes-app'
                    }
                ]
            )
            
            # Wait for table to be created
            self.log("Waiting for table to be created...")
            table.wait_until_exists()
            
            self.log(f"✅ DynamoDB table 'NotesTable' created successfully")
            return True
            
        except Exception as e:
            self.log(f"❌ Failed to create DynamoDB table: {str(e)}", "ERROR")
            return False

    def check_s3_connectivity(self):
        """Check S3 connectivity"""
        self.log("Checking S3 connectivity...")
        
        try:
            s3 = boto3.client('s3', region_name=self.aws_region)
            
            # List buckets
            response = s3.list_buckets()
            bucket_names = [bucket['Name'] for bucket in response['Buckets']]
            
            self.log(f"✅ S3 connection successful")
            self.log(f"   Available buckets: {len(bucket_names)} buckets found")
            
            # Check if our notes bucket exists
            notes_bucket_pattern = 'notes-app'
            notes_buckets = [name for name in bucket_names if notes_bucket_pattern in name]
            
            if notes_buckets:
                self.log(f"✅ Notes app buckets found: {notes_buckets}")
                return True
            else:
                self.log(f"⚠️  No notes app buckets found")
                return self.create_local_s3_bucket()
                
        except Exception as e:
            self.log(f"❌ S3 connection failed: {str(e)}", "ERROR")
            return False

    def create_local_s3_bucket(self):
        """Create S3 bucket for local development"""
        self.log("Creating S3 bucket for local development...")
        
        try:
            s3 = boto3.client('s3', region_name=self.aws_region)
            
            # Generate unique bucket name
            import time
            bucket_name = f'notes-app-local-dev-{int(time.time())}'
            
            # Create bucket
            if self.aws_region == 'us-east-1':
                s3.create_bucket(Bucket=bucket_name)
            else:
                s3.create_bucket(
                    Bucket=bucket_name,
                    CreateBucketConfiguration={'LocationConstraint': self.aws_region}
                )
            
            # Enable versioning
            s3.put_bucket_versioning(
                Bucket=bucket_name,
                VersioningConfiguration={'Status': 'Enabled'}
            )
            
            # Add CORS configuration for local development
            cors_configuration = {
                'CORSRules': [
                    {
                        'AllowedHeaders': ['*'],
                        'AllowedMethods': ['GET', 'POST', 'PUT', 'DELETE'],
                        'AllowedOrigins': [
                            f'http://localhost:{self.local_port}',
                            'http://localhost:3000'
                        ],
                        'ExposeHeaders': ['ETag'],
                        'MaxAgeSeconds': 3000
                    }
                ]
            }
            s3.put_bucket_cors(Bucket=bucket_name, CORSConfiguration=cors_configuration)
            
            # Tag the bucket
            s3.put_bucket_tagging(
                Bucket=bucket_name,
                Tagging={
                    'TagSet': [
                        {'Key': 'Environment', 'Value': 'local-development'},
                        {'Key': 'Application', 'Value': 'notes-app'}
                    ]
                }
            )
            
            self.log(f"✅ S3 bucket '{bucket_name}' created successfully")
            
            # Update environment variables
            self.update_env_with_bucket(bucket_name)
            
            return True
            
        except Exception as e:
            self.log(f"❌ Failed to create S3 bucket: {str(e)}", "ERROR")
            return False

    def update_env_with_bucket(self, bucket_name):
        """Update .env.local with bucket name"""
        env_local_path = self.project_root / '.env.local'
        
        try:
            # Read current content
            if env_local_path.exists():
                with open(env_local_path, 'r') as f:
                    content = f.read()
            else:
                content = ""
            
            # Add or update S3 bucket configuration
            if 'S3_BUCKET=' in content:
                # Replace existing
                lines = content.split('\n')
                for i, line in enumerate(lines):
                    if line.startswith('S3_BUCKET='):
                        lines[i] = f'S3_BUCKET={bucket_name}'
                content = '\n'.join(lines)
            else:
                # Add new
                content += f'\n\n# S3 Bucket for local development\nS3_BUCKET={bucket_name}\n'
            
            # Write back
            with open(env_local_path, 'w') as f:
                f.write(content)
                
            self.log(f"✅ Updated .env.local with S3 bucket: {bucket_name}")
            
        except Exception as e:
            self.log(f"⚠️  Failed to update .env.local: {str(e)}")

    def update_env_file(self):
        """Update main .env file for local development"""
        self.log("Updating .env file for local development...")
        
        env_path = self.project_root / '.env'
        
        try:
            # Read current .env
            if env_path.exists():
                with open(env_path, 'r') as f:
                    lines = f.readlines()
            else:
                lines = []
            
            # Update API base URL for local development
            updated_lines = []
            api_url_updated = False
            
            for line in lines:
                if line.startswith('VITE_API_BASE_URL='):
                    # Check if it's pointing to AWS or local
                    if 'amazonaws.com' in line:
                        # Keep AWS URL but add comment for local option
                        updated_lines.append(line)
                        updated_lines.append(f'# For local development, use: VITE_API_BASE_URL=http://localhost:{self.local_port}/api\n')
                    else:
                        # Update to local URL
                        updated_lines.append(f'VITE_API_BASE_URL=http://localhost:{self.local_port}/api\n')
                    api_url_updated = True
                else:
                    updated_lines.append(line)
            
            # Add API URL if not found
            if not api_url_updated:
                updated_lines.append(f'\n# Local development API URL\nVITE_API_BASE_URL=http://localhost:{self.local_port}/api\n')
            
            # Write back
            with open(env_path, 'w') as f:
                f.writelines(updated_lines)
                
            self.log(f"✅ Updated .env file for local development on port {self.local_port}")
            
        except Exception as e:
            self.log(f"❌ Failed to update .env file: {str(e)}", "ERROR")

    def test_api_connectivity(self):
        """Test API connectivity"""
        self.log("Testing API connectivity...")
        
        try:
            import requests
            
            # Test local API
            local_url = f'http://localhost:{self.local_port}/api/notes'
            
            try:
                response = requests.get(local_url, timeout=5)
                if response.status_code == 200:
                    self.log(f"✅ Local API responding at {local_url}")
                    return True
                else:
                    self.log(f"⚠️  Local API returned {response.status_code}")
            except requests.exceptions.RequestException:
                self.log(f"⚠️  Local API not responding at {local_url}")
            
            # Test AWS API as fallback
            aws_url = 'https://qv5y9ticxe.execute-api.us-east-1.amazonaws.com/dev/api/notes'
            try:
                response = requests.get(aws_url, timeout=10)
                if response.status_code == 200:
                    self.log(f"✅ AWS API responding at {aws_url}")
                    self.log("   Consider updating .env to use AWS API for now")
                    return True
                else:
                    self.log(f"⚠️  AWS API returned {response.status_code}")
            except requests.exceptions.RequestException:
                self.log(f"⚠️  AWS API not responding")
            
            return False
            
        except ImportError:
            self.log("⚠️  requests module not available for API testing")
            return True  # Assume OK if we can't test

    def start_local_backend(self):
        """Start local backend server"""
        self.log("Checking if local backend can be started...")
        
        backend_path = self.project_root / 'backend'
        
        if not backend_path.exists():
            self.log("❌ Backend directory not found", "ERROR")
            return False
        
        # Check if SAM is available
        try:
            result = subprocess.run(['sam', '--version'], capture_output=True, text=True)
            if result.returncode == 0:
                self.log(f"✅ SAM CLI available: {result.stdout.strip()}")
                
                # Try to start local API
                self.log(f"To start local backend, run:")
                self.log(f"   cd backend")
                self.log(f"   sam local start-api --port {self.local_port}")
                
                return True
            else:
                self.log("❌ SAM CLI not working", "ERROR")
                return False
                
        except FileNotFoundError:
            self.log("❌ SAM CLI not installed", "ERROR")
            self.log("   Install with: pip install aws-sam-cli")
            return False

    def setup_local_development(self):
        """Setup complete local development environment"""
        self.log("🚀 Setting up local development environment for Notes App")
        
        success_count = 0
        total_checks = 5
        
        # Check AWS credentials
        if self.check_aws_credentials():
            success_count += 1
        
        # Check DynamoDB
        if self.check_dynamodb_connectivity():
            success_count += 1
        
        # Check S3
        if self.check_s3_connectivity():
            success_count += 1
        
        # Update environment files
        try:
            self.update_env_file()
            success_count += 1
        except Exception as e:
            self.log(f"❌ Failed to update environment: {str(e)}", "ERROR")
        
        # Test API connectivity
        if self.test_api_connectivity():
            success_count += 1
        
        # Check local backend capability
        self.start_local_backend()
        
        # Summary
        self.log("\n" + "="*60)
        self.log("LOCAL DEVELOPMENT SETUP SUMMARY")
        self.log("="*60)
        self.log(f"Successfully configured: {success_count}/{total_checks} components")
        
        if success_count >= 4:
            self.log("✅ Local development environment is ready!")
            self.log("\n📋 Next Steps:")
            self.log(f"1. Start frontend: npm run dev (will run on port {self.local_port})")
            self.log("2. For local backend: cd backend && sam local start-api")
            self.log("3. Or use AWS deployed backend (already configured)")
            self.log("\n🔗 Your app will be available at:")
            self.log(f"   Frontend: http://localhost:{self.local_port}")
            self.log(f"   API: Check .env file for VITE_API_BASE_URL")
        else:
            self.log("⚠️  Some components need attention")
            self.log("   Check the error messages above and resolve issues")
        
        return success_count >= 4


def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Setup local development environment for Notes App')
    parser.add_argument('--port', type=int, default=8081, help='Local development port')
    parser.add_argument('--aws-region', default='us-east-1', help='AWS region')
    
    args = parser.parse_args()
    
    setup = LocalDevSetup()
    setup.local_port = args.port
    setup.aws_region = args.aws_region
    
    success = setup.setup_local_development()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
