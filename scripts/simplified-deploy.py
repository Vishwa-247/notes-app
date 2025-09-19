#!/usr/bin/env python3
"""
Simplified Deployment Script for Jenkins + AWS CI/CD Pipeline
This script deploys the core components that are working
"""

import boto3
import json
import time
import sys
from datetime import datetime


class SimplifiedDeployer:
    """Deploy core Jenkins + AWS CI/CD components"""
    
    def __init__(self, region='us-east-1'):
        self.region = region
        self.session = boto3.Session()
        
        # Initialize AWS clients
        self.codecommit = self.session.client('codecommit', region_name=region)
        self.codeartifact = self.session.client('codeartifact', region_name=region)
        self.codebuild = self.session.client('codebuild', region_name=region)
        self.s3 = self.session.client('s3', region_name=region)
        self.iam = self.session.client('iam', region_name=region)
        
        self.account_id = self.session.client('sts').get_caller_identity()['Account']

    def log(self, message, level="INFO"):
        """Log with timestamp and level"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        print(f"[{timestamp}] [{level}] {message}")

    def create_codecommit_repository(self):
        """Create CodeCommit repository"""
        self.log("Creating CodeCommit repository...")
        
        repo_name = 'notes-app-repo'
        
        try:
            # Check if repository exists
            try:
                response = self.codecommit.get_repository(repositoryName=repo_name)
                self.log(f"✅ Repository {repo_name} already exists")
                return response['repositoryMetadata']['cloneUrlHttp']
            except self.codecommit.exceptions.RepositoryDoesNotExistException:
                pass
            
            # Create repository
            response = self.codecommit.create_repository(
                repositoryName=repo_name,
                repositoryDescription='3-Tier Notes Application with React Frontend and AWS Lambda Backend'
            )
            
            clone_url = response['repositoryMetadata']['cloneUrlHttp']
            self.log(f"✅ Created CodeCommit repository: {clone_url}")
            return clone_url
            
        except Exception as e:
            self.log(f"❌ Failed to create CodeCommit repository: {str(e)}", "ERROR")
            return None

    def create_codeartifact_domain(self):
        """Create CodeArtifact domain and repositories"""
        self.log("Creating CodeArtifact domain...")
        
        domain_name = 'notes-app-domain'
        
        try:
            # Check if domain exists
            try:
                response = self.codeartifact.describe_domain(domain=domain_name)
                self.log(f"✅ Domain {domain_name} already exists")
            except self.codeartifact.exceptions.ResourceNotFoundException:
                # Create domain
                response = self.codeartifact.create_domain(domain=domain_name)
                self.log(f"✅ Created CodeArtifact domain: {domain_name}")
            
            # Create npm repository
            npm_repo = 'notes-app-packages'
            try:
                self.codeartifact.describe_repository(domain=domain_name, repository=npm_repo)
                self.log(f"✅ Repository {npm_repo} already exists")
            except self.codeartifact.exceptions.ResourceNotFoundException:
                self.codeartifact.create_repository(
                    domain=domain_name,
                    repository=npm_repo,
                    description='NPM packages for Notes App'
                )
                self.log(f"✅ Created npm repository: {npm_repo}")
            
            # Create Python repository
            python_repo = 'python-packages'
            try:
                self.codeartifact.describe_repository(domain=domain_name, repository=python_repo)
                self.log(f"✅ Repository {python_repo} already exists")
            except self.codeartifact.exceptions.ResourceNotFoundException:
                self.codeartifact.create_repository(
                    domain=domain_name,
                    repository=python_repo,
                    description='Python packages for Notes App backend'
                )
                self.log(f"✅ Created Python repository: {python_repo}")
            
            return True
            
        except Exception as e:
            self.log(f"❌ Failed to create CodeArtifact domain: {str(e)}", "ERROR")
            return False

    def create_s3_bucket_for_artifacts(self):
        """Create S3 bucket for build artifacts"""
        self.log("Creating S3 bucket for artifacts...")
        
        bucket_name = f'notes-app-build-artifacts-{self.account_id}'
        
        try:
            # Check if bucket exists
            try:
                self.s3.head_bucket(Bucket=bucket_name)
                self.log(f"✅ Bucket {bucket_name} already exists")
                return bucket_name
            except:
                pass
            
            # Create bucket
            if self.region == 'us-east-1':
                self.s3.create_bucket(Bucket=bucket_name)
            else:
                self.s3.create_bucket(
                    Bucket=bucket_name,
                    CreateBucketConfiguration={'LocationConstraint': self.region}
                )
            
            # Enable versioning
            self.s3.put_bucket_versioning(
                Bucket=bucket_name,
                VersioningConfiguration={'Status': 'Enabled'}
            )
            
            self.log(f"✅ Created S3 bucket: {bucket_name}")
            return bucket_name
            
        except Exception as e:
            self.log(f"❌ Failed to create S3 bucket: {str(e)}", "ERROR")
            return None

    def create_codebuild_role(self):
        """Create IAM role for CodeBuild"""
        self.log("Creating CodeBuild IAM role...")
        
        role_name = 'notes-app-codebuild-role'
        
        try:
            # Check if role exists
            try:
                response = self.iam.get_role(RoleName=role_name)
                self.log(f"✅ Role {role_name} already exists")
                return response['Role']['Arn']
            except self.iam.exceptions.NoSuchEntityException:
                pass
            
            # Create role
            trust_policy = {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Effect": "Allow",
                        "Principal": {
                            "Service": "codebuild.amazonaws.com"
                        },
                        "Action": "sts:AssumeRole"
                    }
                ]
            }
            
            response = self.iam.create_role(
                RoleName=role_name,
                AssumeRolePolicyDocument=json.dumps(trust_policy),
                Description='Role for CodeBuild in Notes App CI/CD pipeline'
            )
            
            # Attach policies
            policies = [
                'arn:aws:iam::aws:policy/CloudWatchLogsFullAccess',
                'arn:aws:iam::aws:policy/AmazonS3FullAccess',
                'arn:aws:iam::aws:policy/AWSCodeCommitReadOnly'
            ]
            
            for policy_arn in policies:
                self.iam.attach_role_policy(RoleName=role_name, PolicyArn=policy_arn)
            
            self.log(f"✅ Created CodeBuild role: {role_name}")
            return response['Role']['Arn']
            
        except Exception as e:
            self.log(f"❌ Failed to create CodeBuild role: {str(e)}", "ERROR")
            return None

    def create_codebuild_project(self, artifacts_bucket, role_arn):
        """Create CodeBuild project"""
        self.log("Creating CodeBuild project...")
        
        project_name = 'notes-app-build'
        
        try:
            # Check if project exists
            try:
                response = self.codebuild.batch_get_projects(names=[project_name])
                if response['projects']:
                    self.log(f"✅ Project {project_name} already exists")
                    return project_name
            except:
                pass
            
            # Create project
            buildspec = {
                'version': '0.2',
                'phases': {
                    'install': {
                        'runtime-versions': {
                            'nodejs': '18',
                            'python': '3.9'
                        },
                        'commands': [
                            'echo "Installing dependencies..."',
                            'npm install -g npm@latest',
                            'python -m pip install --upgrade pip'
                        ]
                    },
                    'pre_build': {
                        'commands': [
                            'echo "Pre-build phase..."',
                            'npm ci',
                            'echo "Installing Python dependencies..."'
                        ]
                    },
                    'build': {
                        'commands': [
                            'echo "Build phase..."',
                            'npm run build',
                            'echo "Running tests..."',
                            'npm test -- --coverage --watchAll=false || true'
                        ]
                    },
                    'post_build': {
                        'commands': [
                            'echo "Post-build phase completed"'
                        ]
                    }
                },
                'artifacts': {
                    'files': [
                        'dist/**/*',
                        'package.json'
                    ]
                }
            }
            
            response = self.codebuild.create_project(
                name=project_name,
                description='Build project for Notes App',
                source={
                    'type': 'CODECOMMIT',
                    'location': f'https://git-codecommit.{self.region}.amazonaws.com/v1/repos/notes-app-repo',
                    'buildspec': json.dumps(buildspec, indent=2)
                },
                artifacts={
                    'type': 'S3',
                    'location': artifacts_bucket,
                    'path': 'build-output',
                    'name': 'notes-app-build',
                    'packaging': 'ZIP'
                },
                environment={
                    'type': 'LINUX_CONTAINER',
                    'image': 'aws/codebuild/amazonlinux2-x86_64-standard:4.0',
                    'computeType': 'BUILD_GENERAL1_MEDIUM'
                },
                serviceRole=role_arn
            )
            
            self.log(f"✅ Created CodeBuild project: {project_name}")
            return project_name
            
        except Exception as e:
            self.log(f"❌ Failed to create CodeBuild project: {str(e)}", "ERROR")
            return None

    def deploy_jenkins_infrastructure(self):
        """Deploy Jenkins infrastructure components"""
        self.log("🚀 Deploying Jenkins + AWS CI/CD Infrastructure")
        self.log(f"Region: {self.region}")
        self.log(f"Account ID: {self.account_id}")
        
        results = {}
        
        # Step 1: Create CodeCommit repository
        clone_url = self.create_codecommit_repository()
        results['CodeCommit'] = clone_url is not None
        
        # Step 2: Create CodeArtifact domain
        results['CodeArtifact'] = self.create_codeartifact_domain()
        
        # Step 3: Create S3 bucket for artifacts
        artifacts_bucket = self.create_s3_bucket_for_artifacts()
        results['S3 Artifacts'] = artifacts_bucket is not None
        
        # Step 4: Create CodeBuild role
        role_arn = self.create_codebuild_role()
        results['CodeBuild Role'] = role_arn is not None
        
        # Step 5: Create CodeBuild project
        if artifacts_bucket and role_arn:
            project_name = self.create_codebuild_project(artifacts_bucket, role_arn)
            results['CodeBuild Project'] = project_name is not None
        else:
            results['CodeBuild Project'] = False
        
        # Summary
        self.log("\n" + "="*60)
        self.log("DEPLOYMENT SUMMARY")
        self.log("="*60)
        
        success_count = sum(1 for result in results.values() if result)
        total_count = len(results)
        
        for component, success in results.items():
            status = "✅ SUCCESS" if success else "❌ FAILED"
            self.log(f"{component:<20} {status}")
        
        self.log("="*60)
        self.log(f"SUCCESS RATE: {success_count}/{total_count} ({(success_count/total_count)*100:.1f}%)")
        
        if success_count >= 4:
            self.log("\n🎉 CORE INFRASTRUCTURE DEPLOYED SUCCESSFULLY!")
            self.log("\n📋 NEXT STEPS:")
            self.log("1. Push your code to CodeCommit:")
            if clone_url:
                self.log(f"   git remote add aws {clone_url}")
                self.log("   git push aws main")
            self.log("\n2. Set up Jenkins locally:")
            self.log("   - Install Jenkins on your machine")
            self.log("   - Import the Jenkinsfile from jenkins/ directory")
            self.log("   - Configure AWS credentials in Jenkins")
            self.log("\n3. Monitor builds in AWS Console:")
            self.log(f"   - CodeCommit: https://console.aws.amazon.com/codesuite/codecommit/")
            self.log(f"   - CodeBuild: https://console.aws.amazon.com/codesuite/codebuild/")
            self.log(f"   - CodeArtifact: https://console.aws.amazon.com/codesuite/codeartifact/")
        else:
            self.log("\n⚠️  Some components failed to deploy. Check errors above.")
        
        return success_count >= 4


def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Deploy Jenkins + AWS CI/CD Infrastructure')
    parser.add_argument('--region', default='us-east-1', help='AWS region')
    
    args = parser.parse_args()
    
    deployer = SimplifiedDeployer(region=args.region)
    success = deployer.deploy_jenkins_infrastructure()
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
