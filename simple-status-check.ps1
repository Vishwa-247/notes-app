Write-Host "🔍 AWS NOTES APP STATUS CHECK" -ForegroundColor Cyan
Write-Host "=" * 40

# Check AWS Connection
Write-Host "`n✅ AWS Connection..." -ForegroundColor Green
$account = aws sts get-caller-identity --query "Account" --output text
Write-Host "   Account: $account" -ForegroundColor White

# Check Lambda Functions
Write-Host "`n🚀 Lambda Functions..." -ForegroundColor Green
aws lambda list-functions --query "Functions[].{Name:FunctionName,Runtime:Runtime}" --output table

# Check DynamoDB Tables
Write-Host "`n📊 DynamoDB Tables..." -ForegroundColor Green
aws dynamodb list-tables --output table

# Check API Gateway
Write-Host "`n🌐 API Gateway..." -ForegroundColor Green
aws apigateway get-rest-apis --query "items[].{Name:name,Id:id}" --output table

# Test API Endpoint
Write-Host "`n🧪 Testing API..." -ForegroundColor Green
$apiUrl = "https://qv5y9ticxe.execute-api.us-east-1.amazonaws.com/Prod/api/notes"
try {
    $response = Invoke-RestMethod -Uri $apiUrl -Method GET
    Write-Host "   ✅ API Working! Found $($response.items.Count) notes" -ForegroundColor White
} catch {
    Write-Host "   ❌ API Error: $($_.Exception.Message)" -ForegroundColor Red
}

# Check S3 Buckets
Write-Host "`n📦 S3 Buckets..." -ForegroundColor Green
aws s3 ls

Write-Host "`n🎉 STATUS CHECK COMPLETE!" -ForegroundColor Cyan
Write-Host "`n📱 Frontend: http://localhost:8080/" -ForegroundColor Green
Write-Host "🔗 API: https://qv5y9ticxe.execute-api.us-east-1.amazonaws.com/Prod/api/notes" -ForegroundColor Green
