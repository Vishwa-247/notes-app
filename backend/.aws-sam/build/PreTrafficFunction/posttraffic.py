#!/usr/bin/env python3
"""
Post-traffic hook for CodeDeploy canary deployments
This function runs after traffic has been shifted to validate the deployment
"""

import json
import logging
import time
from typing import Any, Dict, List

import boto3
import requests

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Post-traffic hook handler for CodeDeploy
    
    This function:
    1. Validates the new deployment is handling traffic correctly
    2. Checks response times and error rates
    3. Validates business logic functionality
    4. Reports status to CodeDeploy
    """
    
    logger.info(f"Post-traffic hook started: {json.dumps(event)}")
    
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
        
        # Extract API Gateway URL from deployment group or environment
        api_url = _get_api_gateway_url(deployment_info, deployment_group_info)
        if not api_url:
            raise Exception("Could not determine API Gateway URL")
        
        logger.info(f"Validating API endpoint: {api_url}")
        
        # Test 1: Basic API health check
        try:
            health_result = _test_api_health(api_url)
            if not health_result['success']:
                raise Exception(f"API health check failed: {health_result['error']}")
            logger.info("✅ API health check passed")
        except Exception as e:
            logger.error(f"❌ API health check failed: {str(e)}")
            return _report_failure(codedeploy, deployment_id, lifecycle_event_hook_execution_id, str(e))
        
        # Test 2: Response time validation
        try:
            response_time_result = _test_response_times(api_url)
            if not response_time_result['success']:
                raise Exception(f"Response time validation failed: {response_time_result['error']}")
            logger.info(f"✅ Response time validation passed (avg: {response_time_result['avg_time']:.2f}ms)")
        except Exception as e:
            logger.error(f"❌ Response time validation failed: {str(e)}")
            return _report_failure(codedeploy, deployment_id, lifecycle_event_hook_execution_id, str(e))
        
        # Test 3: Business logic validation
        try:
            business_logic_result = _test_business_logic(api_url)
            if not business_logic_result['success']:
                raise Exception(f"Business logic validation failed: {business_logic_result['error']}")
            logger.info("✅ Business logic validation passed")
        except Exception as e:
            logger.error(f"❌ Business logic validation failed: {str(e)}")
            return _report_failure(codedeploy, deployment_id, lifecycle_event_hook_execution_id, str(e))
        
        # Test 4: Error rate validation
        try:
            error_rate_result = _test_error_rates(api_url)
            if not error_rate_result['success']:
                raise Exception(f"Error rate validation failed: {error_rate_result['error']}")
            logger.info(f"✅ Error rate validation passed (error rate: {error_rate_result['error_rate']:.2f}%)")
        except Exception as e:
            logger.error(f"❌ Error rate validation failed: {str(e)}")
            return _report_failure(codedeploy, deployment_id, lifecycle_event_hook_execution_id, str(e))
        
        # Test 5: CloudWatch metrics validation
        try:
            metrics_result = _validate_cloudwatch_metrics(deployment_info)
            if not metrics_result['success']:
                logger.warning(f"⚠️ CloudWatch metrics validation failed (non-critical): {metrics_result['error']}")
            else:
                logger.info("✅ CloudWatch metrics validation passed")
        except Exception as e:
            logger.warning(f"⚠️ CloudWatch metrics validation failed (non-critical): {str(e)}")
        
        # All tests passed - report success
        logger.info("🎉 All post-traffic validation tests passed!")
        return _report_success(codedeploy, deployment_id, lifecycle_event_hook_execution_id)
        
    except Exception as e:
        logger.error(f"❌ Post-traffic hook failed: {str(e)}")
        return _report_failure(codedeploy, deployment_id, lifecycle_event_hook_execution_id, str(e))

def _get_api_gateway_url(deployment_info: Dict[str, Any], deployment_group_info: Dict[str, Any]) -> str:
    """Extract API Gateway URL from deployment information"""
    try:
        # Try to get from environment variables or deployment group tags
        # This is a simplified approach - in practice, you might store this in Parameter Store
        stage = deployment_info['deploymentInfo'].get('deploymentConfigName', 'dev')
        
        # For this example, we'll construct the URL based on common patterns
        # In a real implementation, you'd get this from CloudFormation outputs or Parameter Store
        region = boto3.Session().region_name or 'us-east-1'
        
        # This is a placeholder - you should get the actual API Gateway URL from your infrastructure
        return f"https://api-{stage}.notes-app.{region}.amazonaws.com"
        
    except Exception as e:
        logger.error(f"Failed to get API Gateway URL: {str(e)}")
        return ""

def _test_api_health(api_url: str) -> Dict[str, Any]:
    """Test basic API health"""
    try:
        response = requests.get(f"{api_url}/api/notes", timeout=10)
        
        # Accept 200 (success) or 404 (no notes yet)
        if response.status_code in [200, 404]:
            return {'success': True, 'status_code': response.status_code}
        else:
            return {'success': False, 'error': f'Unexpected status code: {response.status_code}'}
            
    except requests.exceptions.Timeout:
        return {'success': False, 'error': 'Request timeout'}
    except requests.exceptions.ConnectionError:
        return {'success': False, 'error': 'Connection error'}
    except Exception as e:
        return {'success': False, 'error': str(e)}

def _test_response_times(api_url: str, num_requests: int = 5) -> Dict[str, Any]:
    """Test API response times"""
    try:
        response_times = []
        
        for i in range(num_requests):
            start_time = time.time()
            response = requests.get(f"{api_url}/api/notes", timeout=10)
            end_time = time.time()
            
            response_time = (end_time - start_time) * 1000  # Convert to milliseconds
            response_times.append(response_time)
            
            if response.status_code not in [200, 404]:
                return {'success': False, 'error': f'Request {i+1} failed with status {response.status_code}'}
        
        avg_time = sum(response_times) / len(response_times)
        max_time = max(response_times)
        
        # Fail if average response time > 2 seconds or max > 5 seconds
        if avg_time > 2000:
            return {'success': False, 'error': f'Average response time too high: {avg_time:.2f}ms'}
        if max_time > 5000:
            return {'success': False, 'error': f'Max response time too high: {max_time:.2f}ms'}
        
        return {
            'success': True,
            'avg_time': avg_time,
            'max_time': max_time,
            'response_times': response_times
        }
        
    except Exception as e:
        return {'success': False, 'error': str(e)}

def _test_business_logic(api_url: str) -> Dict[str, Any]:
    """Test business logic by performing CRUD operations"""
    try:
        # Test 1: Create a note
        test_note = {
            "title": f"Post-traffic test note {int(time.time())}",
            "body": "This is a test note created during post-traffic validation"
        }
        
        create_response = requests.post(
            f"{api_url}/api/notes",
            json=test_note,
            timeout=10
        )
        
        if create_response.status_code not in [200, 201]:
            return {'success': False, 'error': f'Create note failed: {create_response.status_code}'}
        
        created_note = create_response.json()
        note_id = created_note.get('id')
        
        if not note_id:
            return {'success': False, 'error': 'Create note response missing ID'}
        
        # Test 2: Read the note
        read_response = requests.get(f"{api_url}/api/notes/{note_id}", timeout=10)
        
        if read_response.status_code != 200:
            return {'success': False, 'error': f'Read note failed: {read_response.status_code}'}
        
        read_note = read_response.json()
        if read_note.get('title') != test_note['title']:
            return {'success': False, 'error': 'Read note data mismatch'}
        
        # Test 3: Update the note
        update_data = {"title": "Updated test note"}
        update_response = requests.patch(
            f"{api_url}/api/notes/{note_id}",
            json=update_data,
            timeout=10
        )
        
        if update_response.status_code != 200:
            return {'success': False, 'error': f'Update note failed: {update_response.status_code}'}
        
        # Test 4: Delete the note
        delete_response = requests.delete(f"{api_url}/api/notes/{note_id}", timeout=10)
        
        if delete_response.status_code not in [200, 204]:
            return {'success': False, 'error': f'Delete note failed: {delete_response.status_code}'}
        
        return {'success': True, 'note_id': note_id}
        
    except Exception as e:
        return {'success': False, 'error': str(e)}

def _test_error_rates(api_url: str, num_requests: int = 10) -> Dict[str, Any]:
    """Test error rates by making multiple requests"""
    try:
        error_count = 0
        total_requests = 0
        
        for i in range(num_requests):
            try:
                response = requests.get(f"{api_url}/api/notes", timeout=10)
                total_requests += 1
                
                # Count 4xx and 5xx as errors (but 404 is OK for empty notes)
                if response.status_code >= 400 and response.status_code != 404:
                    error_count += 1
                    
            except Exception:
                error_count += 1
                total_requests += 1
        
        error_rate = (error_count / total_requests) * 100 if total_requests > 0 else 0
        
        # Fail if error rate > 5%
        if error_rate > 5:
            return {'success': False, 'error': f'Error rate too high: {error_rate:.2f}%'}
        
        return {
            'success': True,
            'error_rate': error_rate,
            'error_count': error_count,
            'total_requests': total_requests
        }
        
    except Exception as e:
        return {'success': False, 'error': str(e)}

def _validate_cloudwatch_metrics(deployment_info: Dict[str, Any]) -> Dict[str, Any]:
    """Validate CloudWatch metrics for the deployment"""
    try:
        cloudwatch = boto3.client('cloudwatch')
        
        # Get function name from deployment info
        # This is a simplified approach - you'd need to extract the actual function name
        function_name = "notes-handler"  # This should be extracted from deployment info
        
        # Check for recent errors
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
        
        if error_count > 10:  # Allow some errors during deployment
            return {'success': False, 'error': f'Too many errors in CloudWatch: {error_count}'}
        
        return {'success': True, 'error_count': error_count}
        
    except Exception as e:
        return {'success': False, 'error': str(e)}

def _report_success(codedeploy_client, deployment_id: str, lifecycle_event_hook_execution_id: str) -> Dict[str, Any]:
    """Report successful post-traffic validation to CodeDeploy"""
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
                'message': 'Post-traffic validation successful',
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
    """Report failed post-traffic validation to CodeDeploy"""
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
                'message': 'Post-traffic validation failed',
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
