#!/usr/bin/env python3
"""
AWS DevOps CI/CD Pipeline Deployment Script for Notes App
This script deploys the complete CI/CD infrastructure including:
- CodeCommit, CodeArtifact, CodeBuild, CodeDeploy, CodePipeline
- Canary deployments with CloudWatch monitoring
"""

import boto3
import json
import time
import sys
import os
from datetime import datetime


class DevOpsPipelineDeployer:
    """Deploy complete CI/CD pipeline for Notes App"""
    
    def __init__(self, region='us-east-1', profile=None):
        self.region = region
        self.session = boto3.Session(profile_name=profile) if profile else boto3.Session()
        
        # Initialize AWS clients
        self.cloudformation = self.session.client('cloudformation', region_name=region)
        self.codecommit = self.session.client('codecommit', region_name=region)
        self.codebuild = self.session.client('codebuild', region_name=region)
        self.codepipeline = self.session.client('codepipeline', region_name=region)
        self.s3 = self.session.client('s3', region_name=region)
        self.iam = self.session.client('iam', region_name=region)
        
        self.account_id = self.session.client('sts').get_caller_identity()['Account']
        
        # Stack names
        self.stacks = {
            'codecommit': 'notes-app-codecommit',
            'codeartifact': 'notes-app-codeartifact',
            'codebuild': 'notes-app-codebuild',
            'codedeploy': 'notes-app-codedeploy',
            'codepipeline': 'notes-app-codepipeline'
        }

    def log(self, message, level="INFO"):
        """Log with timestamp and level"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        print(f"[{timestamp}] [{level}] {message}")

    def wait_for_stack_operation(self, stack_name, operation="CREATE"):
        """Wait for CloudFormation stack operation to complete"""
        self.log(f"Waiting for stack {stack_name} {operation.lower()} to complete...")
        
        if operation == "CREATE":
            waiter = self.cloudformation.get_waiter('stack_create_complete')
        elif operation == "UPDATE":
            waiter = self.cloudformation.get_waiter('stack_update_complete')
        elif operation == "DELETE":
            waiter = self.cloudformation.get_waiter('stack_delete_complete')
        else:
            raise ValueError(f"Unknown operation: {operation}")
        
        try:
            waiter.wait(
                StackName=stack_name,
                WaiterConfig={
                    'Delay': 30,
                    'MaxAttempts': 60
                }
            )
            self.log(f"Stack {stack_name} {operation.lower()} completed successfully", "SUCCESS")
            return True
        except Exception as e:
            self.log(f"Stack {stack_name} {operation.lower()} failed: {str(e)}", "ERROR")
            return False

    def check_stack_exists(self, stack_name):
        """Check if CloudFormation stack exists"""
        try:
            response = self.cloudformation.describe_stacks(StackName=stack_name)
            status = response['Stacks'][0]['StackStatus']
            if status in ['DELETE_COMPLETE', 'DELETE_IN_PROGRESS']:
                return False
            return True
        except self.cloudformation.exceptions.ClientError as e:
            if 'does not exist' in str(e):
                return False
            raise

    def deploy_stack(self, stack_name, template_path, parameters=None):
        """Deploy or update CloudFormation stack"""
        self.log(f"Deploying stack: {stack_name}")
        
        # Read template
        with open(template_path, 'r') as f:
            template_body = f.read()
        
        # Prepare parameters
        cf_parameters = []
        if parameters:
            for key, value in parameters.items():
                cf_parameters.append({
                    'ParameterKey': key,
                    'ParameterValue': str(value)
                })
        
        # Check if stack exists
        stack_exists = self.check_stack_exists(stack_name)
        
        try:
            if stack_exists:
                self.log(f"Updating existing stack: {stack_name}")
                response = self.cloudformation.update_stack(
                    StackName=stack_name,
                    TemplateBody=template_body,
                    Parameters=cf_parameters,
                    Capabilities=['CAPABILITY_IAM', 'CAPABILITY_NAMED_IAM']
                )
                return self.wait_for_stack_operation(stack_name, "UPDATE")
            else:
                self.log(f"Creating new stack: {stack_name}")
                response = self.cloudformation.create_stack(
                    StackName=stack_name,
                    TemplateBody=template_body,
                    Parameters=cf_parameters,
                    Capabilities=['CAPABILITY_IAM', 'CAPABILITY_NAMED_IAM']
                )
                return self.wait_for_stack_operation(stack_name, "CREATE")
        
        except self.cloudformation.exceptions.ClientError as e:
            if 'No updates are to be performed' in str(e):
                self.log(f"No updates needed for stack: {stack_name}", "INFO")
                return True
            else:
                self.log(f"Failed to deploy stack {stack_name}: {str(e)}", "ERROR")
                return False

    def get_stack_outputs(self, stack_name):
        """Get CloudFormation stack outputs"""
        try:
            response = self.cloudformation.describe_stacks(StackName=stack_name)
            outputs = response['Stacks'][0].get('Outputs', [])
            return {output['OutputKey']: output['OutputValue'] for output in outputs}
        except Exception as e:
            self.log(f"Failed to get outputs for stack {stack_name}: {str(e)}", "ERROR")
            return {}

    def setup_codecommit_repository(self):
        """Set up CodeCommit repository and push initial code"""
        self.log("Setting up CodeCommit repository...")
        
        # Deploy CodeCommit stack
        success = self.deploy_stack(
            self.stacks['codecommit'],
            'infrastructure/codecommit-setup.yaml',
            {
                'RepositoryName': 'notes-app-repo',
                'RepositoryDescription': '3-Tier Notes Application with React Frontend and AWS Lambda Backend'
            }
        )
        
        if not success:
            return False
        
        # Get repository details
        outputs = self.get_stack_outputs(self.stacks['codecommit'])
        clone_url = outputs.get('RepositoryCloneUrlHttp')
        
        if clone_url:
            self.log(f"CodeCommit repository created: {clone_url}")
            self.log("To push your code:")
            self.log(f"git remote add aws {clone_url}")
            self.log("git push aws main")
        
        return True

    def setup_codeartifact(self):
        """Set up CodeArtifact for package management"""
        self.log("Setting up CodeArtifact...")
        
        success = self.deploy_stack(
            self.stacks['codeartifact'],
            'infrastructure/codeartifact-setup.yaml',
            {
                'DomainName': 'notes-app-domain',
                'RepositoryName': 'notes-app-packages',
                'ExternalRepositoryName': 'npm-public'
            }
        )
        
        if success:
            outputs = self.get_stack_outputs(self.stacks['codeartifact'])
            self.log("CodeArtifact setup completed")
            if outputs.get('NpmRegistryUrl'):
                self.log(f"npm registry: {outputs['NpmRegistryUrl']}")
            if outputs.get('PipIndexUrl'):
                self.log(f"pip index: {outputs['PipIndexUrl']}")
        
        return success

    def setup_codebuild(self):
        """Set up CodeBuild projects"""
        self.log("Setting up CodeBuild...")
        
        # Get CodeCommit and CodeArtifact details
        codecommit_outputs = self.get_stack_outputs(self.stacks['codecommit'])
        codeartifact_outputs = self.get_stack_outputs(self.stacks['codeartifact'])
        
        success = self.deploy_stack(
            self.stacks['codebuild'],
            'infrastructure/codebuild-setup.yaml',
            {
                'ProjectName': 'notes-app-build',
                'SourceRepositoryArn': codecommit_outputs.get('RepositoryArn', ''),
                'CodeArtifactDomainArn': codeartifact_outputs.get('DomainArn', ''),
                'CodeArtifactRepositoryArn': codeartifact_outputs.get('MainRepositoryArn', '')
            }
        )
        
        return success

    def setup_codedeploy(self):
        """Set up CodeDeploy for canary deployments"""
        self.log("Setting up CodeDeploy for canary deployments...")
        
        success = self.deploy_stack(
            self.stacks['codedeploy'],
            'infrastructure/codedeploy-setup.yaml',
            {
                'ApplicationName': 'notes-app',
                'LambdaFunctionName': 'NotesHandler',
                'DeploymentConfigName': 'CodeDeployDefault.Lambda10PercentEvery5Minutes'
            }
        )
        
        if success:
            outputs = self.get_stack_outputs(self.stacks['codedeploy'])
            self.log("CodeDeploy setup completed with canary deployment configuration")
            self.log(f"Deployment config: CodeDeployDefault.Lambda10PercentEvery5Minutes")
        
        return success

    def setup_codepipeline(self):
        """Set up CodePipeline to orchestrate CI/CD"""
        self.log("Setting up CodePipeline...")
        
        # Get outputs from other stacks
        codecommit_outputs = self.get_stack_outputs(self.stacks['codecommit'])
        codebuild_outputs = self.get_stack_outputs(self.stacks['codebuild'])
        codedeploy_outputs = self.get_stack_outputs(self.stacks['codedeploy'])
        
        success = self.deploy_stack(
            self.stacks['codepipeline'],
            'infrastructure/codepipeline-setup.yaml',
            {
                'PipelineName': 'notes-app-pipeline',
                'SourceRepositoryName': codecommit_outputs.get('RepositoryName', ''),
                'BuildProjectName': codebuild_outputs.get('BackendBuildProjectName', ''),
                'CodeDeployApplicationName': codedeploy_outputs.get('CodeDeployApplicationName', ''),
                'CodeDeployDeploymentGroupName': codedeploy_outputs.get('CodeDeployDeploymentGroupName', ''),
                'ArtifactsBucketName': codebuild_outputs.get('ArtifactsBucketName', '')
            }
        )
        
        if success:
            outputs = self.get_stack_outputs(self.stacks['codepipeline'])
            pipeline_url = outputs.get('PipelineUrl')
            if pipeline_url:
                self.log(f"CodePipeline created: {pipeline_url}")
        
        return success

    def verify_deployment(self):
        """Verify all components are deployed correctly"""
        self.log("Verifying deployment...")
        
        verification_results = []
        
        # Check each stack
        for stack_type, stack_name in self.stacks.items():
            if self.check_stack_exists(stack_name):
                verification_results.append((stack_type, True))
                self.log(f"✅ {stack_type}: {stack_name} - OK")
            else:
                verification_results.append((stack_type, False))
                self.log(f"❌ {stack_type}: {stack_name} - MISSING")
        
        # Check CodeCommit repository
        try:
            codecommit_outputs = self.get_stack_outputs(self.stacks['codecommit'])
            repo_name = codecommit_outputs.get('RepositoryName')
            if repo_name:
                self.codecommit.get_repository(repositoryName=repo_name)
                self.log(f"✅ CodeCommit repository: {repo_name} - OK")
        except Exception as e:
            self.log(f"❌ CodeCommit repository check failed: {str(e)}")
        
        # Check CodeBuild projects
        try:
            codebuild_outputs = self.get_stack_outputs(self.stacks['codebuild'])
            backend_project = codebuild_outputs.get('BackendBuildProjectName')
            frontend_project = codebuild_outputs.get('FrontendBuildProjectName')
            
            if backend_project:
                self.codebuild.batch_get_projects(names=[backend_project])
                self.log(f"✅ CodeBuild backend project: {backend_project} - OK")
            
            if frontend_project:
                self.codebuild.batch_get_projects(names=[frontend_project])
                self.log(f"✅ CodeBuild frontend project: {frontend_project} - OK")
        except Exception as e:
            self.log(f"❌ CodeBuild projects check failed: {str(e)}")
        
        # Check CodePipeline
        try:
            codepipeline_outputs = self.get_stack_outputs(self.stacks['codepipeline'])
            pipeline_name = codepipeline_outputs.get('PipelineName')
            if pipeline_name:
                self.codepipeline.get_pipeline(name=pipeline_name)
                self.log(f"✅ CodePipeline: {pipeline_name} - OK")
        except Exception as e:
            self.log(f"❌ CodePipeline check failed: {str(e)}")
        
        return all(result for _, result in verification_results)

    def print_summary(self):
        """Print deployment summary"""
        self.log("\n" + "="*60)
        self.log("AWS DEVOPS CI/CD PIPELINE DEPLOYMENT SUMMARY")
        self.log("="*60)
        
        # Get outputs from all stacks
        for stack_type, stack_name in self.stacks.items():
            if self.check_stack_exists(stack_name):
                outputs = self.get_stack_outputs(stack_name)
                self.log(f"\n{stack_type.upper()} Stack: {stack_name}")
                for key, value in outputs.items():
                    self.log(f"  {key}: {value}")
        
        self.log("\n" + "="*60)
        self.log("NEXT STEPS:")
        self.log("="*60)
        self.log("1. Push your code to CodeCommit repository")
        self.log("2. Pipeline will automatically trigger on code push")
        self.log("3. Monitor deployment in CodePipeline console")
        self.log("4. Review canary deployment metrics in CloudWatch")
        self.log("5. Manual approval required for production deployment")

    def deploy_all(self):
        """Deploy complete CI/CD pipeline"""
        self.log("Starting AWS DevOps CI/CD Pipeline Deployment")
        self.log(f"Region: {self.region}")
        self.log(f"Account ID: {self.account_id}")
        
        steps = [
            ("CodeCommit Repository", self.setup_codecommit_repository),
            ("CodeArtifact Package Management", self.setup_codeartifact),
            ("CodeBuild Projects", self.setup_codebuild),
            ("CodeDeploy Canary Deployment", self.setup_codedeploy),
            ("CodePipeline Orchestration", self.setup_codepipeline)
        ]
        
        for step_name, step_function in steps:
            self.log(f"\n{'='*60}")
            self.log(f"STEP: {step_name}")
            self.log('='*60)
            
            if not step_function():
                self.log(f"Failed to complete step: {step_name}", "ERROR")
                return False
        
        # Verify deployment
        self.log(f"\n{'='*60}")
        self.log("VERIFICATION")
        self.log('='*60)
        
        if self.verify_deployment():
            self.log("All components deployed successfully!", "SUCCESS")
            self.print_summary()
            return True
        else:
            self.log("Deployment verification failed", "ERROR")
            return False

    def cleanup_all(self):
        """Clean up all deployed resources"""
        self.log("Starting cleanup of all CI/CD resources...")
        
        # Delete stacks in reverse order
        cleanup_order = ['codepipeline', 'codedeploy', 'codebuild', 'codeartifact', 'codecommit']
        
        for stack_type in cleanup_order:
            stack_name = self.stacks[stack_type]
            if self.check_stack_exists(stack_name):
                self.log(f"Deleting stack: {stack_name}")
                try:
                    self.cloudformation.delete_stack(StackName=stack_name)
                    self.wait_for_stack_operation(stack_name, "DELETE")
                except Exception as e:
                    self.log(f"Failed to delete stack {stack_name}: {str(e)}", "ERROR")
            else:
                self.log(f"Stack {stack_name} does not exist")


def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Deploy AWS DevOps CI/CD Pipeline for Notes App')
    parser.add_argument('--region', default='us-east-1', help='AWS region')
    parser.add_argument('--profile', help='AWS profile to use')
    parser.add_argument('--cleanup', action='store_true', help='Clean up all resources')
    
    args = parser.parse_args()
    
    deployer = DevOpsPipelineDeployer(region=args.region, profile=args.profile)
    
    if args.cleanup:
        deployer.cleanup_all()
    else:
        success = deployer.deploy_all()
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
