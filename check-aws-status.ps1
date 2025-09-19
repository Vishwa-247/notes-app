# AWS Status Check Script for Notes App
Write-Host "🔍 CHECKING AWS INFRASTRUCTURE STATUS" -ForegroundColor Cyan
Write-Host "=" * 50

# Check AWS Connection
Write-Host "`n✅ CHECKING AWS CONNECTION..." -ForegroundColor Green
try {
    $identity = aws sts get-caller-identity --query "Account" --output text
    Write-Host "   Account ID: $identity" -ForegroundColor White
} catch {
    Write-Host "   ❌ AWS CLI not configured" -ForegroundColor Red
    exit 1
}

# Check Lambda Functions
Write-Host "`n🚀 CHECKING LAMBDA FUNCTIONS..." -ForegroundColor Green
$lambdas = aws lambda list-functions --query "Functions[?contains(FunctionName, `'notes`') || contains(FunctionName, `'Notes`')].{Name:FunctionName,Runtime:Runtime,State:State}" --output json | ConvertFrom-Json
foreach ($lambda in $lambdas) {
    Write-Host "   ✅ $($lambda.Name) ($($lambda.Runtime))" -ForegroundColor White
}

# Check DynamoDB Tables
Write-Host "`n📊 CHECKING DYNAMODB TABLES..." -ForegroundColor Green
$tables = aws dynamodb list-tables --query "TableNames[?contains(@, 'otes')]" --output json | ConvertFrom-Json
foreach ($table in $tables) {
    Write-Host "   ✅ $table" -ForegroundColor White
    
    # Count items in table
    try {
        $count = aws dynamodb scan --table-name $table --select "COUNT" --query "Count" --output text
        Write-Host "      📝 Items in table: $count" -ForegroundColor Yellow
    } catch {
        Write-Host "      ⚠️ Could not count items" -ForegroundColor Yellow
    }
}

# Check API Gateway
Write-Host "`n🌐 CHECKING API GATEWAY..." -ForegroundColor Green
$apis = aws apigateway get-rest-apis --query "items[?contains(name, 'notes') || contains(name, 'Notes')].{Name:name,Id:id}" --output json | ConvertFrom-Json
foreach ($api in $apis) {
    Write-Host "   ✅ $($api.Name) (ID: $($api.Id))" -ForegroundColor White
    
    # Check stages
    $stages = aws apigateway get-stages --rest-api-id $api.Id --query "item[].stageName" --output json | ConvertFrom-Json
    foreach ($stage in $stages) {
        $endpoint = "https://$($api.Id).execute-api.us-east-1.amazonaws.com/$stage"
        Write-Host "      🔗 $stage: $endpoint" -ForegroundColor Yellow
    }
}

# Test API Endpoint
Write-Host "`n🧪 TESTING API ENDPOINT..." -ForegroundColor Green
$apiUrl = "https://qv5y9ticxe.execute-api.us-east-1.amazonaws.com/Prod/api/notes"
try {
    $response = Invoke-RestMethod -Uri $apiUrl -Method GET -ContentType "application/json"
    $itemCount = $response.items.Count
    Write-Host "   ✅ API working! Found $itemCount notes" -ForegroundColor White
    
    if ($itemCount -gt 0) {
        Write-Host "   📝 Sample notes:" -ForegroundColor Yellow
        foreach ($note in $response.items | Select-Object -First 3) {
            Write-Host "      • $($note.title)" -ForegroundColor White
        }
    }
} catch {
    Write-Host "   ❌ API test failed: $($_.Exception.Message)" -ForegroundColor Red
}

# Check S3 Buckets
Write-Host "`n📦 CHECKING S3 BUCKETS..." -ForegroundColor Green
$buckets = aws s3api list-buckets --query "Buckets[?contains(Name, 'notes')].Name" --output json | ConvertFrom-Json
foreach ($bucket in $buckets) {
    Write-Host "   ✅ $bucket" -ForegroundColor White
}

# Frontend Status
Write-Host "`n🎨 FRONTEND STATUS..." -ForegroundColor Green
Write-Host "   🌐 Local URL: http://localhost:8080/" -ForegroundColor White
Write-Host "   📱 Network URL: http://192.168.0.116:8080/" -ForegroundColor White

# Environment Check
Write-Host "`n⚙️ ENVIRONMENT CONFIGURATION..." -ForegroundColor Green
$envFile = ".env"
if (Test-Path $envFile) {
    $apiBaseUrl = Get-Content $envFile | Where-Object { $_ -match "VITE_API_BASE_URL" } | Select-Object -First 1
    Write-Host "   $apiBaseUrl" -ForegroundColor White
} else {
    Write-Host "   ⚠️ .env file not found" -ForegroundColor Yellow
}

Write-Host "`n" + "=" * 50
Write-Host "🎉 STATUS CHECK COMPLETE!" -ForegroundColor Cyan
Write-Host "`n📱 Your Notes App should be working at: http://localhost:8080/" -ForegroundColor Green
Write-Host "🔗 API Endpoint: https://qv5y9ticxe.execute-api.us-east-1.amazonaws.com/Prod/api/notes" -ForegroundColor Green
