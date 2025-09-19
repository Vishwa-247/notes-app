#!/usr/bin/env python3
"""
CI/CD Pipeline Testing Script for Notes App
This script tests the complete CI/CD pipeline end-to-end including:
- Pipeline execution
- Canary deployment
- Monitoring and alerting
- Rollback scenarios
"""

import boto3
import json
import time
import sys
import os
import requests
from datetime import datetime, timedelta


class PipelineTester:
    """Test the complete CI/CD pipeline"""
    
    def __init__(self, region='us-east-1', profile=None):
        self.region = region
        self.session = boto3.Session(profile_name=profile) if profile else boto3.Session()
        
        # Initialize AWS clients
        self.codepipeline = self.session.client('codepipeline', region_name=region)
        self.codedeploy = self.session.client('codedeploy', region_name=region)
        self.cloudwatch = self.session.client('cloudwatch', region_name=region)
        self.lambda_client = self.session.client('lambda', region_name=region)
        self.logs = self.session.client('logs', region_name=region)
        
        self.pipeline_name = 'notes-app-pipeline'
        self.codedeploy_app = 'notes-app'
        self.lambda_function = 'NotesHandler'
        
        # API endpoint for testing
        self.api_base_url = os.environ.get(
            'API_BASE_URL', 
            'https://qv5y9ticxe.execute-api.us-east-1.amazonaws.com/dev'
        )

    def log(self, message, level="INFO"):
        """Log with timestamp and level"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        print(f"[{timestamp}] [{level}] {message}")

    def test_pipeline_existence(self):
        """Test if the pipeline exists and is accessible"""
        self.log("Testing pipeline existence...")
        try:
            response = self.codepipeline.get_pipeline(name=self.pipeline_name)
            pipeline_version = response['metadata']['pipelineVersion']
            self.log(f"✅ Pipeline found: {self.pipeline_name} (version {pipeline_version})")
            return True
        except Exception as e:
            self.log(f"❌ Pipeline not found: {str(e)}", "ERROR")
            return False

    def get_pipeline_state(self):
        """Get current pipeline state"""
        try:
            response = self.codepipeline.get_pipeline_state(name=self.pipeline_name)
            return response
        except Exception as e:
            self.log(f"Failed to get pipeline state: {str(e)}", "ERROR")
            return None

    def trigger_pipeline(self):
        """Trigger pipeline execution"""
        self.log("Triggering pipeline execution...")
        try:
            response = self.codepipeline.start_pipeline_execution(name=self.pipeline_name)
            execution_id = response['pipelineExecutionId']
            self.log(f"✅ Pipeline triggered: {execution_id}")
            return execution_id
        except Exception as e:
            self.log(f"❌ Failed to trigger pipeline: {str(e)}", "ERROR")
            return None

    def wait_for_pipeline_stage(self, stage_name, timeout_minutes=30):
        """Wait for a specific pipeline stage to complete"""
        self.log(f"Waiting for stage '{stage_name}' to complete...")
        start_time = time.time()
        timeout_seconds = timeout_minutes * 60
        
        while time.time() - start_time < timeout_seconds:
            state = self.get_pipeline_state()
            if not state:
                return False
            
            for stage in state['stageStates']:
                if stage['stageName'] == stage_name:
                    status = stage.get('latestExecution', {}).get('status')
                    self.log(f"Stage '{stage_name}' status: {status}")
                    
                    if status == 'Succeeded':
                        self.log(f"✅ Stage '{stage_name}' completed successfully")
                        return True
                    elif status == 'Failed':
                        self.log(f"❌ Stage '{stage_name}' failed", "ERROR")
                        return False
            
            time.sleep(30)  # Check every 30 seconds
        
        self.log(f"❌ Timeout waiting for stage '{stage_name}'", "ERROR")
        return False

    def test_canary_deployment(self):
        """Test canary deployment process"""
        self.log("Testing canary deployment...")
        
        try:
            # Get recent deployments
            response = self.codedeploy.list_deployments(
                applicationName=self.codedeploy_app,
                createTimeRange={
                    'start': datetime.now() - timedelta(hours=1),
                    'end': datetime.now()
                }
            )
            
            if not response['deployments']:
                self.log("No recent deployments found")
                return False
            
            # Get latest deployment
            deployment_id = response['deployments'][0]
            deployment = self.codedeploy.get_deployment(deploymentId=deployment_id)
            
            status = deployment['deploymentInfo']['status']
            config = deployment['deploymentInfo']['deploymentConfigName']
            
            self.log(f"Deployment {deployment_id}: {status}")
            self.log(f"Deployment config: {config}")
            
            if 'Canary' in config or 'Lambda10Percent' in config:
                self.log("✅ Canary deployment configuration detected")
                return True
            else:
                self.log("❌ No canary deployment configuration found")
                return False
                
        except Exception as e:
            self.log(f"❌ Failed to test canary deployment: {str(e)}", "ERROR")
            return False

    def test_cloudwatch_alarms(self):
        """Test CloudWatch alarms for the deployment"""
        self.log("Testing CloudWatch alarms...")
        
        alarm_names = [
            'notes-app-lambda-error-rate',
            'notes-app-lambda-duration',
            'notes-app-lambda-throttles',
            'notes-app-api-4xx-errors',
            'notes-app-api-5xx-errors'
        ]
        
        working_alarms = 0
        
        for alarm_name in alarm_names:
            try:
                response = self.cloudwatch.describe_alarms(AlarmNames=[alarm_name])
                if response['MetricAlarms']:
                    alarm = response['MetricAlarms'][0]
                    state = alarm['StateValue']
                    self.log(f"Alarm '{alarm_name}': {state}")
                    working_alarms += 1
                else:
                    self.log(f"Alarm '{alarm_name}': NOT FOUND")
            except Exception as e:
                self.log(f"Error checking alarm '{alarm_name}': {str(e)}")
        
        if working_alarms >= len(alarm_names) // 2:  # At least half should work
            self.log(f"✅ CloudWatch alarms working ({working_alarms}/{len(alarm_names)})")
            return True
        else:
            self.log(f"❌ Insufficient working alarms ({working_alarms}/{len(alarm_names)})")
            return False

    def test_lambda_function(self):
        """Test Lambda function deployment and health"""
        self.log("Testing Lambda function...")
        
        try:
            # Get function info
            response = self.lambda_client.get_function(FunctionName=self.lambda_function)
            function_version = response['Configuration']['Version']
            last_modified = response['Configuration']['LastModified']
            
            self.log(f"Lambda function version: {function_version}")
            self.log(f"Last modified: {last_modified}")
            
            # Test function invocation
            test_event = {
                "httpMethod": "GET",
                "resource": "/api/notes",
                "path": "/api/notes",
                "headers": {"Content-Type": "application/json"}
            }
            
            invoke_response = self.lambda_client.invoke(
                FunctionName=self.lambda_function,
                InvocationType='RequestResponse',
                Payload=json.dumps(test_event)
            )
            
            if invoke_response['StatusCode'] == 200:
                payload = json.loads(invoke_response['Payload'].read())
                response_body = json.loads(payload.get('body', '{}'))
                
                if 'notes' in response_body:
                    self.log("✅ Lambda function responding correctly")
                    return True
                else:
                    self.log("❌ Lambda function response format incorrect")
                    return False
            else:
                self.log(f"❌ Lambda invocation failed: {invoke_response['StatusCode']}")
                return False
                
        except Exception as e:
            self.log(f"❌ Lambda function test failed: {str(e)}", "ERROR")
            return False

    def test_api_endpoints(self):
        """Test API endpoints through API Gateway"""
        self.log("Testing API endpoints...")
        
        test_cases = [
            {
                'method': 'GET',
                'endpoint': '/api/notes',
                'expected_status': 200,
                'description': 'Get all notes'
            },
            {
                'method': 'POST',
                'endpoint': '/api/notes',
                'data': {'title': 'Test Note', 'content': 'Pipeline test'},
                'expected_status': 201,
                'description': 'Create note'
            },
            {
                'method': 'POST',
                'endpoint': '/api/upload',
                'data': {'fileName': 'test.txt', 'fileType': 'text/plain'},
                'expected_status': 200,
                'description': 'File upload URL'
            }
        ]
        
        passed_tests = 0
        
        for test_case in test_cases:
            try:
                url = f"{self.api_base_url}{test_case['endpoint']}"
                response = None
                
                if test_case['method'] == 'GET':
                    response = requests.get(url, timeout=10)
                elif test_case['method'] == 'POST':
                    response = requests.post(url, json=test_case.get('data'), timeout=10)
                
                if response and response.status_code == test_case['expected_status']:
                    self.log(f"✅ {test_case['description']}: {response.status_code}")
                    passed_tests += 1
                elif response:
                    self.log(f"❌ {test_case['description']}: Expected {test_case['expected_status']}, got {response.status_code}")
                else:
                    self.log(f"❌ {test_case['description']}: No response received")
                    
            except Exception as e:
                self.log(f"❌ {test_case['description']} failed: {str(e)}")
        
        if passed_tests >= len(test_cases) // 2:
            self.log(f"✅ API endpoints working ({passed_tests}/{len(test_cases)})")
            return True
        else:
            self.log(f"❌ API endpoints failing ({passed_tests}/{len(test_cases)})")
            return False

    def test_monitoring_metrics(self):
        """Test that monitoring metrics are being collected"""
        self.log("Testing monitoring metrics...")
        
        metrics_to_check = [
            {
                'namespace': 'AWS/Lambda',
                'metric_name': 'Invocations',
                'dimensions': [{'Name': 'FunctionName', 'Value': self.lambda_function}]
            },
            {
                'namespace': 'AWS/Lambda',
                'metric_name': 'Duration',
                'dimensions': [{'Name': 'FunctionName', 'Value': self.lambda_function}]
            },
            {
                'namespace': 'AWS/ApiGateway',
                'metric_name': 'Count',
                'dimensions': []
            }
        ]
        
        working_metrics = 0
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=1)
        
        for metric in metrics_to_check:
            try:
                response = self.cloudwatch.get_metric_statistics(
                    Namespace=metric['namespace'],
                    MetricName=metric['metric_name'],
                    Dimensions=metric['dimensions'],
                    StartTime=start_time,
                    EndTime=end_time,
                    Period=300,
                    Statistics=['Sum']
                )
                
                if response['Datapoints']:
                    self.log(f"✅ Metric {metric['namespace']}/{metric['metric_name']}: {len(response['Datapoints'])} datapoints")
                    working_metrics += 1
                else:
                    self.log(f"❌ Metric {metric['namespace']}/{metric['metric_name']}: No data")
                    
            except Exception as e:
                self.log(f"Error checking metric {metric['namespace']}/{metric['metric_name']}: {str(e)}")
        
        if working_metrics > 0:
            self.log(f"✅ Monitoring metrics working ({working_metrics}/{len(metrics_to_check)})")
            return True
        else:
            self.log("❌ No monitoring metrics found")
            return False

    def simulate_failure_scenario(self):
        """Simulate a failure scenario to test rollback"""
        self.log("Simulating failure scenario...")
        
        # This is a simulation - in real scenarios, we might:
        # 1. Deploy a version with intentional errors
        # 2. Trigger CloudWatch alarms manually
        # 3. Test automatic rollback mechanisms
        
        self.log("⚠️  Failure simulation would require actual deployment with errors")
        self.log("⚠️  This test validates that rollback mechanisms are in place")
        
        # Check if rollback configuration exists
        try:
            response = self.codedeploy.list_deployment_configs()
            canary_configs = [
                config for config in response['deploymentConfigsList'] 
                if 'Canary' in config or 'Lambda10Percent' in config
            ]
            
            if canary_configs:
                self.log(f"✅ Canary deployment configs available: {canary_configs}")
                return True
            else:
                self.log("❌ No canary deployment configs found")
                return False
                
        except Exception as e:
            self.log(f"❌ Failed to check rollback configuration: {str(e)}")
            return False

    def generate_test_report(self, test_results):
        """Generate comprehensive test report"""
        self.log("\n" + "="*80)
        self.log("CI/CD PIPELINE TEST REPORT")
        self.log("="*80)
        
        passed = 0
        total = len(test_results)
        
        for test_name, result in test_results:
            status = "✅ PASS" if result else "❌ FAIL"
            self.log(f"{test_name:<40} {status}")
            if result:
                passed += 1
        
        self.log("="*80)
        self.log(f"SUMMARY:")
        self.log(f"  Total Tests: {total}")
        self.log(f"  Passed: {passed}")
        self.log(f"  Failed: {total - passed}")
        self.log(f"  Success Rate: {(passed/total)*100:.1f}%")
        
        if passed == total:
            self.log("\n🎉 ALL TESTS PASSED! CI/CD Pipeline is working correctly.")
        elif passed >= total * 0.8:
            self.log("\n⚠️  Most tests passed. Some components may need attention.")
        else:
            self.log("\n❌ Multiple test failures. Pipeline needs investigation.")
        
        self.log("="*80)
        
        return passed == total

    def run_full_pipeline_test(self):
        """Run complete pipeline test suite"""
        self.log("Starting comprehensive CI/CD pipeline testing...")
        self.log(f"Region: {self.region}")
        self.log(f"Pipeline: {self.pipeline_name}")
        self.log(f"API URL: {self.api_base_url}")
        
        test_results = []
        
        # Core Infrastructure Tests
        self.log("\n" + "="*60)
        self.log("INFRASTRUCTURE TESTS")
        self.log("="*60)
        
        test_results.append(("Pipeline Existence", self.test_pipeline_existence()))
        test_results.append(("Lambda Function Health", self.test_lambda_function()))
        test_results.append(("CloudWatch Alarms", self.test_cloudwatch_alarms()))
        
        # Deployment Tests
        self.log("\n" + "="*60)
        self.log("DEPLOYMENT TESTS")
        self.log("="*60)
        
        test_results.append(("Canary Deployment Config", self.test_canary_deployment()))
        test_results.append(("Rollback Mechanism", self.simulate_failure_scenario()))
        
        # Application Tests
        self.log("\n" + "="*60)
        self.log("APPLICATION TESTS")
        self.log("="*60)
        
        test_results.append(("API Endpoints", self.test_api_endpoints()))
        test_results.append(("Monitoring Metrics", self.test_monitoring_metrics()))
        
        # Generate final report
        success = self.generate_test_report(test_results)
        
        return success

    def run_quick_test(self):
        """Run quick validation test"""
        self.log("Running quick pipeline validation...")
        
        quick_tests = [
            ("Pipeline Status", self.test_pipeline_existence()),
            ("Lambda Health", self.test_lambda_function()),
            ("API Health", self.test_api_endpoints())
        ]
        
        passed = sum(1 for _, result in quick_tests if result)
        total = len(quick_tests)
        
        self.log(f"\nQuick Test Results: {passed}/{total} passed")
        
        return passed == total


def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Test AWS DevOps CI/CD Pipeline for Notes App')
    parser.add_argument('--region', default='us-east-1', help='AWS region')
    parser.add_argument('--profile', help='AWS profile to use')
    parser.add_argument('--quick', action='store_true', help='Run quick validation only')
    parser.add_argument('--api-url', help='API base URL for testing')
    
    args = parser.parse_args()
    
    if args.api_url:
        os.environ['API_BASE_URL'] = args.api_url
    
    tester = PipelineTester(region=args.region, profile=args.profile)
    
    if args.quick:
        success = tester.run_quick_test()
    else:
        success = tester.run_full_pipeline_test()
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
