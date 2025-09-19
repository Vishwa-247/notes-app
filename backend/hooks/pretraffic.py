#!/usr/bin/env python3
"""
Pre-traffic hook for CodeDeploy canary deployments
This function runs before traffic is shifted to the new Lambda version
"""

import json
import logging
import time
from typing import Any, Dict

import boto3

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Pre-traffic hook handler for CodeDeploy
    
    This function:
    1. Validates the new Lambda function is healthy
    2. Runs basic smoke tests
    3. Checks function configuration
    4. Reports status to CodeDeploy
    """
    
    logger.info(f"Pre-traffic hook started: {json.dumps(event)}")
    
    try:
        # Extract deployment information
        deployment_id = event.get('DeploymentId')
        lifecycle_event_hook_execution_id = event.get('LifecycleEventHookExecutionId')
        
        if not deployment_id or not lifecycle_event_hook_execution_id:
            raise ValueError("Missing required deployment parameters")
        
        # Initialize CodeDeploy client
        codedeploy = boto3.client('codedeploy')
        
        # Get deployment details
        deployment_info = codedeploy.get_deployment(deploymentId=deployment_id)
        deployment_group_info = codedeploy.get_deployment_group(
            applicationName=deployment_info['deploymentInfo']['applicationName'],
            deploymentGroupName=deployment_info['deploymentInfo']['deploymentGroupName']
        )
        
        # Extract Lambda function name from deployment group
        lambda_config = deployment_group_info['deploymentGroupInfo']['loadBalancerInfo']['targetGroupInfoList'][0]
        function_name = lambda_config['targetGroupName'].replace('lambda-', '')
        
        logger.info(f"Validating Lambda function: {function_name}")
        
        # Initialize Lambda client
        lambda_client = boto3.client('lambda')
        
        # Test 1: Check if function exists and is active
        try:
            function_info = lambda_client.get_function(FunctionName=function_name)
            if function_info['Configuration']['State'] != 'Active':
                raise Exception(f"Function {function_name} is not in Active state")
            logger.info("✅ Function state validation passed")
        except Exception as e:
            logger.error(f"❌ Function state validation failed: {str(e)}")
            return _report_failure(codedeploy, deployment_id, lifecycle_event_hook_execution_id, str(e))
        
        # Test 2: Basic function invocation test
        try:
            test_payload = {
                "httpMethod": "GET",
                "resource": "/api/notes",
                "path": "/api/notes",
                "pathParameters": None,
                "body": None
            }
            
            response = lambda_client.invoke(
                FunctionName=function_name,
                InvocationType='RequestResponse',
                Payload=json.dumps(test_payload)
            )
            
            if response['StatusCode'] != 200:
                raise Exception(f"Function invocation returned status {response['StatusCode']}")
            
            # Parse response
            response_payload = json.loads(response['Payload'].read())
            if response_payload.get('statusCode') not in [200, 404]:  # 404 is OK for empty notes
                raise Exception(f"Function returned unexpected status: {response_payload.get('statusCode')}")
            
            logger.info("✅ Function invocation test passed")
            
        except Exception as e:
            logger.error(f"❌ Function invocation test failed: {str(e)}")
            return _report_failure(codedeploy, deployment_id, lifecycle_event_hook_execution_id, str(e))
        
        # Test 3: Check function configuration
        try:
            config = function_info['Configuration']
            
            # Validate timeout
            if config.get('Timeout', 0) > 30:
                logger.warning(f"Function timeout is {config.get('Timeout')}s, consider optimizing")
            
            # Validate memory
            if config.get('MemorySize', 0) < 128:
                logger.warning(f"Function memory is {config.get('MemorySize')}MB, consider increasing")
            
            # Validate environment variables
            env_vars = config.get('Environment', {}).get('Variables', {})
            required_vars = ['NOTES_TABLE', 'ATTACHMENTS_BUCKET']
            missing_vars = [var for var in required_vars if var not in env_vars]
            
            if missing_vars:
                raise Exception(f"Missing required environment variables: {missing_vars}")
            
            logger.info("✅ Function configuration validation passed")
            
        except Exception as e:
            logger.error(f"❌ Function configuration validation failed: {str(e)}")
            return _report_failure(codedeploy, deployment_id, lifecycle_event_hook_execution_id, str(e))
        
        # Test 4: Check CloudWatch metrics (if available)
        try:
            cloudwatch = boto3.client('cloudwatch')
            
            # Check for recent errors (last 5 minutes)
            end_time = time.time()
            start_time = end_time - 300  # 5 minutes ago
            
            response = cloudwatch.get_metric_statistics(
                Namespace='AWS/Lambda',
                MetricName='Errors',
                Dimensions=[
                    {
                        'Name': 'FunctionName',
                        'Value': function_name
                    }
                ],
                StartTime=time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(start_time)),
                EndTime=time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(end_time)),
                Period=300,
                Statistics=['Sum']
            )
            
            error_count = sum(point['Sum'] for point in response.get('Datapoints', []))
            if error_count > 0:
                logger.warning(f"Found {error_count} errors in the last 5 minutes")
            
            logger.info("✅ CloudWatch metrics check passed")
            
        except Exception as e:
            logger.warning(f"⚠️ CloudWatch metrics check failed (non-critical): {str(e)}")
        
        # All tests passed - report success
        logger.info("🎉 All pre-traffic validation tests passed!")
        return _report_success(codedeploy, deployment_id, lifecycle_event_hook_execution_id)
        
    except Exception as e:
        logger.error(f"❌ Pre-traffic hook failed: {str(e)}")
        return _report_failure(codedeploy, deployment_id, lifecycle_event_hook_execution_id, str(e))

def _report_success(codedeploy_client, deployment_id: str, lifecycle_event_hook_execution_id: str) -> Dict[str, Any]:
    """Report successful pre-traffic validation to CodeDeploy"""
    try:
        codedeploy_client.put_lifecycle_event_hook_execution_status(
            deploymentId=deployment_id,
            lifecycleEventHookExecutionId=lifecycle_event_hook_execution_id,
            status='Succeeded'
        )
        logger.info("✅ Successfully reported to CodeDeploy")
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Pre-traffic validation successful',
                'deploymentId': deployment_id
            })
        }
    except Exception as e:
        logger.error(f"❌ Failed to report success to CodeDeploy: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': f'Failed to report success: {str(e)}'
            })
        }

def _report_failure(codedeploy_client, deployment_id: str, lifecycle_event_hook_execution_id: str, error_message: str) -> Dict[str, Any]:
    """Report failed pre-traffic validation to CodeDeploy"""
    try:
        codedeploy_client.put_lifecycle_event_hook_execution_status(
            deploymentId=deployment_id,
            lifecycleEventHookExecutionId=lifecycle_event_hook_execution_id,
            status='Failed'
        )
        logger.info("❌ Successfully reported failure to CodeDeploy")
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Pre-traffic validation failed',
                'error': error_message,
                'deploymentId': deployment_id
            })
        }
    except Exception as e:
        logger.error(f"❌ Failed to report failure to CodeDeploy: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': f'Failed to report failure: {str(e)}'
            })
        }
