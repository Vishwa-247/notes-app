#!/bin/bash

# Jenkins Setup Script for Notes App CI/CD Pipeline
# This script sets up Jenkins with all required plugins and configurations

set -e

echo "🚀 Setting up Jenkins for Notes App CI/CD Pipeline"

# Jenkins installation directory (modify as needed)
JENKINS_HOME=${JENKINS_HOME:-"/var/lib/jenkins"}
JENKINS_URL=${JENKINS_URL:-"http://localhost:8080"}

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if Jenkins is running
check_jenkins() {
    log_info "Checking Jenkins status..."
    if curl -s "${JENKINS_URL}" > /dev/null; then
        log_info "✅ Jenkins is running at ${JENKINS_URL}"
        return 0
    else
        log_error "❌ Jenkins is not accessible at ${JENKINS_URL}"
        return 1
    fi
}

# Install required Jenkins plugins
install_jenkins_plugins() {
    log_info "Installing required Jenkins plugins..."
    
    # List of required plugins
    PLUGINS=(
        "pipeline-stage-view"
        "workflow-aggregator"
        "git"
        "aws-codecommit-trigger"
        "aws-codebuild"
        "aws-codepipeline"
        "amazon-ecr"
        "pipeline-aws"
        "nodejs"
        "python"
        "slack"
        "htmlpublisher"
        "junit"
        "coverage"
        "cobertura"
        "build-timeout"
        "credentials-binding"
        "environment-injector"
        "ws-cleanup"
        "ansible"
        "docker-workflow"
        "pipeline-utility-steps"
        "http_request"
        "json-path"
    )
    
    # Install plugins using Jenkins CLI
    for plugin in "${PLUGINS[@]}"; do
        log_info "Installing plugin: ${plugin}"
        java -jar jenkins-cli.jar -s "${JENKINS_URL}" install-plugin "${plugin}" -deploy || true
    done
    
    log_info "✅ Plugins installation completed"
}

# Create Jenkins credentials
setup_jenkins_credentials() {
    log_info "Setting up Jenkins credentials..."
    
    # AWS credentials for CodeCommit
    cat > aws-credentials.xml << EOF
<com.cloudbees.plugins.credentials.impl.UsernamePasswordCredentialsImpl>
  <scope>GLOBAL</scope>
  <id>codecommit-credentials</id>
  <description>AWS CodeCommit Git Credentials</description>
  <username>git-codecommit.us-east-1.amazonaws.com</username>
  <password>{AWS_CODECOMMIT_PASSWORD}</password>
</com.cloudbees.plugins.credentials.impl.UsernamePasswordCredentialsImpl>
EOF

    # AWS account ID
    cat > aws-account-id.xml << EOF
<org.jenkinsci.plugins.plaincredentials.impl.StringCredentialsImpl>
  <scope>GLOBAL</scope>
  <id>aws-account-id</id>
  <description>AWS Account ID</description>
  <secret>{AWS_ACCOUNT_ID}</secret>
</org.jenkinsci.plugins.plaincredentials.impl.StringCredentialsImpl>
EOF

    # Slack token (optional)
    cat > slack-token.xml << EOF
<org.jenkinsci.plugins.plaincredentials.impl.StringCredentialsImpl>
  <scope>GLOBAL</scope>
  <id>slack-token</id>
  <description>Slack Bot Token</description>
  <secret>{SLACK_BOT_TOKEN}</secret>
</org.jenkinsci.plugins.plaincredentials.impl.StringCredentialsImpl>
EOF

    log_warn "⚠️  Please update the credential files with actual values:"
    log_warn "   - aws-credentials.xml: Update with your CodeCommit password"
    log_warn "   - aws-account-id.xml: Update with your AWS Account ID"
    log_warn "   - slack-token.xml: Update with your Slack bot token (optional)"
}

# Create Jenkins job configuration
setup_jenkins_job() {
    log_info "Creating Jenkins job configuration..."
    
    cat > notes-app-job.xml << EOF
<?xml version='1.1' encoding='UTF-8'?>
<flow-definition plugin="workflow-job@2.40">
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
  <definition class="org.jenkinsci.plugins.workflow.cps.CpsScmFlowDefinition" plugin="workflow-cps@2.82">
    <scm class="hudson.plugins.git.GitSCM" plugin="git@4.4.5">
      <configVersion>2</configVersion>
      <userRemoteConfigs>
        <hudson.plugins.git.UserRemoteConfig>
          <url>https://git-codecommit.us-east-1.amazonaws.com/v1/repos/notes-app-repo</url>
          <credentialsId>codecommit-credentials</credentialsId>
        </hudson.plugins.git.UserRemoteConfig>
      </userRemoteConfigs>
      <branches>
        <hudson.plugins.git.BranchSpec>
          <name>*/main</name>
        </hudson.plugins.git.BranchSpec>
      </branches>
      <doGenerateSubmoduleConfigurations>false</doGenerateSubmoduleConfigurations>
      <submoduleCfg class="list"/>
      <extensions/>
    </scm>
    <scriptPath>jenkins/Jenkinsfile</scriptPath>
    <lightweight>true</lightweight>
  </definition>
  <triggers/>
  <disabled>false</disabled>
</flow-definition>
EOF

    log_info "✅ Jenkins job configuration created: notes-app-job.xml"
}

# Setup AWS CLI configuration for Jenkins
setup_aws_cli() {
    log_info "Setting up AWS CLI for Jenkins..."
    
    # Create AWS config directory
    sudo mkdir -p "${JENKINS_HOME}/.aws"
    
    # Create AWS credentials file template
    cat > aws-credentials-template << EOF
[default]
aws_access_key_id = YOUR_ACCESS_KEY_ID
aws_secret_access_key = YOUR_SECRET_ACCESS_KEY
region = us-east-1

[jenkins]
aws_access_key_id = YOUR_JENKINS_ACCESS_KEY_ID
aws_secret_access_key = YOUR_JENKINS_SECRET_ACCESS_KEY
region = us-east-1
EOF

    # Create AWS config file
    cat > aws-config << EOF
[default]
region = us-east-1
output = json

[profile jenkins]
region = us-east-1
output = json
EOF

    log_warn "⚠️  Please update aws-credentials-template with your actual AWS credentials"
    log_warn "   Then copy it to ${JENKINS_HOME}/.aws/credentials"
    log_info "   AWS config file created: aws-config"
}

# Setup Node.js and Python environments
setup_build_tools() {
    log_info "Setting up build tools..."
    
    # Install Node.js (if not already installed)
    if ! command -v node &> /dev/null; then
        log_info "Installing Node.js..."
        curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
        sudo apt-get install -y nodejs
    else
        log_info "✅ Node.js is already installed: $(node --version)"
    fi
    
    # Install Python (if not already installed)
    if ! command -v python3 &> /dev/null; then
        log_info "Installing Python..."
        sudo apt-get update
        sudo apt-get install -y python3 python3-pip python3-venv
    else
        log_info "✅ Python is already installed: $(python3 --version)"
    fi
    
    # Install AWS CLI (if not already installed)
    if ! command -v aws &> /dev/null; then
        log_info "Installing AWS CLI..."
        curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
        unzip awscliv2.zip
        sudo ./aws/install
        rm -rf aws awscliv2.zip
    else
        log_info "✅ AWS CLI is already installed: $(aws --version)"
    fi
    
    # Install SAM CLI
    if ! command -v sam &> /dev/null; then
        log_info "Installing AWS SAM CLI..."
        pip3 install aws-sam-cli
    else
        log_info "✅ AWS SAM CLI is already installed: $(sam --version)"
    fi
}

# Create Jenkins pipeline webhook
setup_codecommit_webhook() {
    log_info "Setting up CodeCommit webhook for Jenkins..."
    
    cat > setup-webhook.py << 'EOF'
#!/usr/bin/env python3
import boto3
import json

def setup_codecommit_webhook():
    codecommit = boto3.client('codecommit', region_name='us-east-1')
    
    # Repository name
    repo_name = 'notes-app-repo'
    
    try:
        # Create repository trigger for Jenkins
        response = codecommit.put_repository_triggers(
            repositoryName=repo_name,
            triggers=[
                {
                    'name': 'jenkins-trigger',
                    'destinationArn': 'arn:aws:sns:us-east-1:ACCOUNT_ID:jenkins-notifications',
                    'customData': 'Jenkins CI/CD trigger for Notes App',
                    'branches': ['main'],
                    'events': ['all']
                }
            ]
        )
        print("✅ CodeCommit webhook configured successfully")
        print(json.dumps(response, indent=2, default=str))
        
    except Exception as e:
        print(f"❌ Failed to setup webhook: {str(e)}")

if __name__ == "__main__":
    setup_codecommit_webhook()
EOF

    chmod +x setup-webhook.py
    log_info "✅ Webhook setup script created: setup-webhook.py"
}

# Create Jenkins startup script
create_jenkins_startup() {
    log_info "Creating Jenkins startup script..."
    
    cat > start-jenkins.sh << 'EOF'
#!/bin/bash

# Jenkins startup script with environment variables

export JAVA_OPTS="-Djenkins.install.runSetupWizard=false -Xmx2g"
export JENKINS_OPTS="--httpPort=8080 --ajp13Port=-1"

# AWS environment variables
export AWS_DEFAULT_REGION=us-east-1
export AWS_REGION=us-east-1

# Start Jenkins
echo "🚀 Starting Jenkins with Notes App configuration..."
sudo systemctl start jenkins

# Wait for Jenkins to start
sleep 30

# Check if Jenkins is running
if curl -s http://localhost:8080 > /dev/null; then
    echo "✅ Jenkins started successfully at http://localhost:8080"
else
    echo "❌ Failed to start Jenkins"
    exit 1
fi
EOF

    chmod +x start-jenkins.sh
    log_info "✅ Jenkins startup script created: start-jenkins.sh"
}

# Main setup function
main() {
    log_info "🚀 Starting Jenkins setup for Notes App CI/CD Pipeline"
    
    # Check if Jenkins is running
    if ! check_jenkins; then
        log_warn "Please start Jenkins first and try again"
        exit 1
    fi
    
    # Setup build tools
    setup_build_tools
    
    # Install Jenkins plugins
    # install_jenkins_plugins
    
    # Setup credentials
    setup_jenkins_credentials
    
    # Setup Jenkins job
    setup_jenkins_job
    
    # Setup AWS CLI
    setup_aws_cli
    
    # Setup CodeCommit webhook
    setup_codecommit_webhook
    
    # Create startup script
    create_jenkins_startup
    
    log_info "✅ Jenkins setup completed!"
    log_info ""
    log_info "📋 Next Steps:"
    log_info "1. Update credential files with actual values"
    log_info "2. Copy AWS credentials to Jenkins home directory"
    log_info "3. Import Jenkins job: notes-app-job.xml"
    log_info "4. Configure CodeCommit webhook using setup-webhook.py"
    log_info "5. Test the pipeline by pushing code to CodeCommit"
    log_info ""
    log_info "🔗 Jenkins URL: ${JENKINS_URL}"
    log_info "📁 Jenkins Home: ${JENKINS_HOME}"
}

# Run main function
main "$@"
