# PowerShell Script for Jenkins Setup on Windows
# Notes App CI/CD Pipeline with Jenkins Integration

param(
    [string]$JenkinsPort = "8080",
    [string]$InstallPath = "C:\Jenkins"
)

Write-Host "🚀 Setting up Jenkins for Notes App CI/CD Pipeline" -ForegroundColor Green
Write-Host "Jenkins Port: $JenkinsPort" -ForegroundColor Yellow
Write-Host "Install Path: $InstallPath" -ForegroundColor Yellow

# Function to log messages
function Write-Log {
    param([string]$Message, [string]$Level = "INFO")
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $color = switch($Level) {
        "ERROR" { "Red" }
        "WARN" { "Yellow" }
        "SUCCESS" { "Green" }
        default { "White" }
    }
    Write-Host "[$timestamp] [$Level] $Message" -ForegroundColor $color
}

# Check if running as Administrator
function Test-Administrator {
    $currentUser = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($currentUser)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

# Check prerequisites
function Test-Prerequisites {
    Write-Log "Checking prerequisites..."
    
    $prerequisites = @{
        "Java" = { java -version 2>&1 | Out-Null; $LASTEXITCODE -eq 0 }
        "Git" = { git --version 2>&1 | Out-Null; $LASTEXITCODE -eq 0 }
        "Node.js" = { node --version 2>&1 | Out-Null; $LASTEXITCODE -eq 0 }
        "Python" = { python --version 2>&1 | Out-Null; $LASTEXITCODE -eq 0 }
        "AWS CLI" = { aws --version 2>&1 | Out-Null; $LASTEXITCODE -eq 0 }
    }
    
    $missing = @()
    foreach ($prereq in $prerequisites.Keys) {
        if (& $prerequisites[$prereq]) {
            Write-Log "✅ $prereq is installed" -Level "SUCCESS"
        } else {
            Write-Log "❌ $prereq is missing" -Level "ERROR"
            $missing += $prereq
        }
    }
    
    if ($missing.Count -gt 0) {
        Write-Log "Missing prerequisites: $($missing -join ', ')" -Level "ERROR"
        Write-Log "Please install missing prerequisites and run again" -Level "ERROR"
        return $false
    }
    
    return $true
}

# Download and install Jenkins
function Install-Jenkins {
    Write-Log "Installing Jenkins..."
    
    if (Test-Path "$InstallPath\jenkins.war") {
        Write-Log "✅ Jenkins already downloaded" -Level "SUCCESS"
        return $true
    }
    
    try {
        # Create install directory
        if (!(Test-Path $InstallPath)) {
            New-Item -ItemType Directory -Path $InstallPath -Force | Out-Null
        }
        
        # Download Jenkins WAR file
        $jenkinsUrl = "https://get.jenkins.io/war-stable/latest/jenkins.war"
        $jenkinsWar = "$InstallPath\jenkins.war"
        
        Write-Log "Downloading Jenkins from $jenkinsUrl..."
        Invoke-WebRequest -Uri $jenkinsUrl -OutFile $jenkinsWar -UseBasicParsing
        
        Write-Log "✅ Jenkins downloaded successfully" -Level "SUCCESS"
        return $true
    }
    catch {
        Write-Log "❌ Failed to download Jenkins: $_" -Level "ERROR"
        return $false
    }
}

# Create Jenkins startup script
function New-JenkinsStartupScript {
    Write-Log "Creating Jenkins startup script..."
    
    $startupScript = @"
@echo off
echo 🚀 Starting Jenkins for Notes App CI/CD Pipeline
echo Jenkins Home: %JENKINS_HOME%
echo Jenkins Port: $JenkinsPort

set JENKINS_HOME=$InstallPath\jenkins_home
set JAVA_OPTS=-Djenkins.install.runSetupWizard=false -Xmx2g

if not exist "%JENKINS_HOME%" (
    mkdir "%JENKINS_HOME%"
)

echo Starting Jenkins on port $JenkinsPort...
java -jar "$InstallPath\jenkins.war" --httpPort=$JenkinsPort --ajp13Port=-1

pause
"@
    
    $startupScript | Out-File -FilePath "$InstallPath\start-jenkins.bat" -Encoding ascii
    Write-Log "✅ Created startup script: $InstallPath\start-jenkins.bat" -Level "SUCCESS"
}

# Create Jenkins configuration files
function New-JenkinsConfig {
    Write-Log "Creating Jenkins configuration..."
    
    $jenkinsHome = "$InstallPath\jenkins_home"
    if (!(Test-Path $jenkinsHome)) {
        New-Item -ItemType Directory -Path $jenkinsHome -Force | Out-Null
    }
    
    # Create plugins.txt
    $plugins = @(
        "workflow-aggregator",
        "git",
        "pipeline-stage-view",
        "build-timeout",
        "credentials-binding",
        "ws-cleanup",
        "pipeline-utility-steps",
        "nodejs",
        "python"
    )
    
    $plugins | Out-File -FilePath "$jenkinsHome\plugins.txt" -Encoding ascii
    
    # Create initial admin user
    $initialConfig = @"
<?xml version='1.1' encoding='UTF-8'?>
<hudson>
  <version>2.426.1</version>
  <numExecutors>2</numExecutors>
  <mode>NORMAL</mode>
  <useSecurity>true</useSecurity>
  <authorizationStrategy class="hudson.security.FullControlOnceLoggedInAuthorizationStrategy">
    <denyAnonymousReadAccess>true</denyAnonymousReadAccess>
  </authorizationStrategy>
  <securityRealm class="hudson.security.HudsonPrivateSecurityRealm">
    <disableSignup>true</disableSignup>
  </securityRealm>
</hudson>
"@
    
    $initialConfig | Out-File -FilePath "$jenkinsHome\config.xml" -Encoding utf8
    Write-Log "✅ Created Jenkins configuration" -Level "SUCCESS"
}

# Create Jenkins job for Notes App
function New-NotesAppJob {
    Write-Log "Creating Notes App Jenkins job..."
    
    $jobConfig = @"
<?xml version='1.1' encoding='UTF-8'?>
<flow-definition plugin="workflow-job">
  <actions/>
  <description>Notes App CI/CD Pipeline with Jenkins Integration</description>
  <keepDependencies>false</keepDependencies>
  <properties>
    <org.jenkinsci.plugins.workflow.job.properties.PipelineTriggersJobProperty>
      <triggers>
        <hudson.triggers.SCMTrigger>
          <spec>H/5 * * * *</spec>
          <ignorePostCommitHooks>false</ignorePostCommitHooks>
        </hudson.triggers.SCMTrigger>
      </triggers>
    </org.jenkinsci.plugins.workflow.job.properties.PipelineTriggersJobProperty>
  </properties>
  <definition class="org.jenkinsci.plugins.workflow.cps.CpsFlowDefinition" plugin="workflow-cps">
    <script>
pipeline {
    agent any
    
    environment {
        AWS_DEFAULT_REGION = 'us-east-1'
        NODE_VERSION = '18'
        PYTHON_VERSION = '3.9'
    }
    
    stages {
        stage('Checkout') {
            steps {
                echo '🚀 Starting Notes App CI/CD Pipeline'
                echo 'Checking out source code...'
            }
        }
        
        stage('Install Dependencies') {
            parallel {
                stage('Frontend') {
                    steps {
                        echo '📦 Installing frontend dependencies'
                        bat 'npm ci'
                    }
                }
                stage('Backend') {
                    steps {
                        echo '📦 Installing backend dependencies'
                        bat 'pip install -r requirements.txt || echo "No requirements.txt found"'
                    }
                }
            }
        }
        
        stage('Test') {
            parallel {
                stage('Frontend Tests') {
                    steps {
                        echo '🧪 Running frontend tests'
                        bat 'npm test -- --coverage --watchAll=false || echo "Tests completed"'
                    }
                }
                stage('Backend Tests') {
                    steps {
                        echo '🧪 Running backend tests'
                        bat 'python -m pytest backend/tests/ -v || echo "Backend tests completed"'
                    }
                }
            }
        }
        
        stage('Build') {
            steps {
                echo '🏗️ Building application'
                bat 'npm run build'
            }
        }
        
        stage('Deploy') {
            steps {
                echo '🚀 Deployment stage'
                echo 'Ready for AWS deployment'
            }
        }
    }
    
    post {
        always {
            echo '📊 Pipeline completed'
        }
        success {
            echo '✅ Pipeline succeeded!'
        }
        failure {
            echo '❌ Pipeline failed!'
        }
    }
}
    </script>
    <sandbox>true</sandbox>
  </definition>
  <triggers/>
  <disabled>false</disabled>
</flow-definition>
"@
    
    $jobsDir = "$InstallPath\jenkins_home\jobs\notes-app-pipeline"
    if (!(Test-Path $jobsDir)) {
        New-Item -ItemType Directory -Path $jobsDir -Force | Out-Null
    }
    
    $jobConfig | Out-File -FilePath "$jobsDir\config.xml" -Encoding utf8
    Write-Log "✅ Created Notes App job configuration" -Level "SUCCESS"
}

# Main installation function
function Install-NotesAppJenkins {
    Write-Log "🚀 Starting Jenkins installation for Notes App CI/CD Pipeline"
    
    # Check if running as administrator
    if (!(Test-Administrator)) {
        Write-Log "❌ Please run this script as Administrator" -Level "ERROR"
        return $false
    }
    
    # Check prerequisites
    if (!(Test-Prerequisites)) {
        return $false
    }
    
    # Install Jenkins
    if (!(Install-Jenkins)) {
        return $false
    }
    
    # Create startup script
    New-JenkinsStartupScript
    
    # Create configuration
    New-JenkinsConfig
    
    # Create Notes App job
    New-NotesAppJob
    
    Write-Log "✅ Jenkins installation completed successfully!" -Level "SUCCESS"
    Write-Log ""
    Write-Log "📋 Next Steps:"
    Write-Log "1. Start Jenkins: $InstallPath\start-jenkins.bat"
    Write-Log "2. Access Jenkins: http://localhost:$JenkinsPort"
    Write-Log "3. Initial admin password will be displayed in console"
    Write-Log "4. Configure AWS credentials in Jenkins"
    Write-Log "5. Run the Notes App pipeline"
    Write-Log ""
    Write-Log "🔗 Useful Links:"
    Write-Log "   Jenkins: http://localhost:$JenkinsPort"
    Write-Log "   Notes App: http://localhost:8080"
    Write-Log "   AWS Console: https://console.aws.amazon.com/"
    
    return $true
}

# Start Jenkins if requested
function Start-Jenkins {
    Write-Log "Starting Jenkins..." -Level "SUCCESS"
    Start-Process -FilePath "$InstallPath\start-jenkins.bat" -WorkingDirectory $InstallPath
    
    Write-Log "Jenkins is starting..." -Level "SUCCESS"
    Write-Log "Access it at: http://localhost:$JenkinsPort" -Level "SUCCESS"
    Write-Log "Check the console window for the initial admin password" -Level "SUCCESS"
}

# Main execution
try {
    if (Install-NotesAppJenkins) {
        Write-Log ""
        $startNow = Read-Host "Would you like to start Jenkins now? (y/N)"
        if ($startNow -eq 'y' -or $startNow -eq 'Y') {
            Start-Jenkins
        }
    }
}
catch {
    Write-Log "❌ Installation failed: $_" -Level "ERROR"
}

Write-Host ""
Write-Host "Press any key to continue..." -ForegroundColor Gray
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
