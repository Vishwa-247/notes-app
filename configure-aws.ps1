# AWS Configuration Script for Notes App
# This script configures AWS credentials and deploys the serverless application

Write-Host "🚀 Configuring AWS for Notes App Deployment" -ForegroundColor Blue
Write-Host "=============================================" -ForegroundColor Blue

# Set AWS credentials
Write-Host "📝 Setting up AWS credentials..." -ForegroundColor Yellow
$env:AWS_ACCESS_KEY_ID = "YOUR-AWS-ACCESS-KEY-HERE"
$env:AWS_SECRET_ACCESS_KEY = "YOUR-AWS-SECRET-KEY-HERE"
$env:AWS_DEFAULT_REGION = "us-east-1"

# Configure AWS CLI
aws configure set aws_access_key_id $env:AWS_ACCESS_KEY_ID
aws configure set aws_secret_access_key $env:AWS_SECRET_ACCESS_KEY
aws configure set default.region $env:AWS_DEFAULT_REGION
aws configure set default.output json

Write-Host "✅ AWS credentials configured" -ForegroundColor Green

# Verify AWS connection
Write-Host "🔍 Verifying AWS connection..." -ForegroundColor Yellow
try {
    $identity = aws sts get-caller-identity | ConvertFrom-Json
    Write-Host "✅ AWS connection successful!" -ForegroundColor Green
    Write-Host "   Account ID: $($identity.Account)" -ForegroundColor Cyan
    Write-Host "   User ARN: $($identity.Arn)" -ForegroundColor Cyan
} catch {
    Write-Host "❌ AWS connection failed. Please check credentials." -ForegroundColor Red
    exit 1
}

# Prompt for notification email
$email = Read-Host "Enter your notification email address"
if (-not ($email -match "^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")) {
    Write-Host "❌ Invalid email format. Please try again." -ForegroundColor Red
    exit 1
}

# Create .env file
Write-Host "📄 Creating environment configuration..." -ForegroundColor Yellow
$envContent = @"
# AWS Configuration for Notes App
AWS_ACCOUNT_ID=$($identity.Account)
AWS_DEFAULT_REGION=us-east-1
NOTIFICATION_EMAIL=$email
NOTES_APP_NAME=notes-app
NOTES_APP_ENVIRONMENT=dev

# Generated on: $(Get-Date)
"@

$envContent | Out-File -FilePath ".env" -Encoding UTF8
Write-Host "✅ Environment file created: .env" -ForegroundColor Green

Write-Host "`n🎯 Ready to deploy! Run the following command:" -ForegroundColor Blue
Write-Host "   .\deploy.sh dev $email" -ForegroundColor Cyan
Write-Host "`nOr for Windows PowerShell:" -ForegroundColor Blue  
Write-Host "   .\deploy-windows.ps1" -ForegroundColor Cyan
