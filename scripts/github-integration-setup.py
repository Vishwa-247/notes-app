#!/usr/bin/env python3
"""
GitHub Integration Setup for Jenkins CI/CD Pipeline
Alternative solution for CodeCommit account limitation
"""

import json
import os
import subprocess
import sys
from datetime import datetime


class GitHubIntegrationSetup:
    """Setup GitHub integration for Jenkins CI/CD pipeline"""
    
    def __init__(self):
        self.project_dir = os.getcwd()
        
    def log(self, message, level="INFO"):
        """Log with timestamp and level"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        print(f"[{timestamp}] [{level}] {message}")

    def check_git_status(self):
        """Check current git status"""
        self.log("Checking Git status...")
        
        try:
            # Check if git repo exists
            result = subprocess.run(['git', 'status'], capture_output=True, text=True, check=True)
            self.log("✅ Git repository detected")
            return True
        except subprocess.CalledProcessError:
            self.log("❌ No Git repository found", "ERROR")
            return False
    
    def setup_github_remote(self, github_url=None):
        """Setup GitHub remote"""
        self.log("Setting up GitHub remote...")
        
        if not github_url:
            self.log("Please create a GitHub repository and provide the URL")
            self.log("Example: https://github.com/yourusername/notes-app.git")
            return False
            
        try:
            # Add GitHub remote
            subprocess.run(['git', 'remote', 'add', 'origin', github_url], check=True)
            self.log(f"✅ Added GitHub remote: {github_url}")
            
            # Push to GitHub
            subprocess.run(['git', 'push', '-u', 'origin', 'main'], check=True)
            self.log("✅ Code pushed to GitHub")
            
            return True
        except subprocess.CalledProcessError as e:
            self.log(f"❌ Failed to setup GitHub remote: {str(e)}", "ERROR")
            return False

    def create_github_webhook_config(self):
        """Create GitHub webhook configuration for Jenkins"""
        webhook_config = {
            "jenkins_webhook_url": "http://your-jenkins-server:8080/github-webhook/",
            "events": [
                "push",
                "pull_request"
            ],
            "content_type": "json",
            "secret": "your-webhook-secret-here"
        }
        
        with open('github-webhook-config.json', 'w') as f:
            json.dump(webhook_config, f, indent=2)
            
        self.log("✅ GitHub webhook configuration created: github-webhook-config.json")
        return True

    def update_jenkinsfile_for_github(self):
        """Update Jenkinsfile to work with GitHub"""
        jenkinsfile_path = 'jenkins/Jenkinsfile'
        
        if not os.path.exists(jenkinsfile_path):
            self.log("❌ Jenkinsfile not found", "ERROR")
            return False
            
        # Read existing Jenkinsfile
        with open(jenkinsfile_path, 'r') as f:
            content = f.read()
        
        # Update for GitHub integration
        github_updates = content.replace(
            'checkout scm',
            '''checkout([$class: 'GitSCM',
                       branches: [[name: '*/main']],
                       userRemoteConfigs: [[url: 'https://github.com/yourusername/notes-app.git']]])'''
        )
        
        # Save updated Jenkinsfile
        github_jenkinsfile_path = 'jenkins/Jenkinsfile-GitHub'
        with open(github_jenkinsfile_path, 'w') as f:
            f.write(github_updates)
            
        self.log("✅ GitHub-compatible Jenkinsfile created: jenkins/Jenkinsfile-GitHub")
        return True

    def create_jenkins_job_config(self):
        """Create Jenkins job configuration for GitHub"""
        job_config = '''<?xml version='1.1' encoding='UTF-8'?>
<flow-definition plugin="workflow-job@2.40">
  <actions/>
  <description>Notes App CI/CD Pipeline with GitHub Integration</description>
  <keepDependencies>false</keepDependencies>
  <properties>
    <org.jenkinsci.plugins.workflow.job.properties.PipelineTriggersJobProperty>
      <triggers>
        <com.cloudbees.jenkins.GitHubPushTrigger plugin="github@1.34.1">
          <spec></spec>
        </com.cloudbees.jenkins.GitHubPushTrigger>
      </triggers>
    </org.jenkinsci.plugins.workflow.job.properties.PipelineTriggersJobProperty>
  </properties>
  <definition class="org.jenkinsci.plugins.workflow.cps.CpsScmFlowDefinition" plugin="workflow-cps@2.87">
    <scm class="hudson.plugins.git.GitSCM" plugin="git@4.8.2">
      <configVersion>2</configVersion>
      <userRemoteConfigs>
        <hudson.plugins.git.UserRemoteConfig>
          <url>https://github.com/yourusername/notes-app.git</url>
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
</flow-definition>'''
        
        with open('jenkins/notes-app-github-job.xml', 'w') as f:
            f.write(job_config)
            
        self.log("✅ Jenkins GitHub job configuration created: jenkins/notes-app-github-job.xml")
        return True

    def create_setup_instructions(self):
        """Create detailed setup instructions"""
        instructions = '''# 🚀 GitHub Integration Setup Instructions

## 📋 Prerequisites
1. Create a GitHub repository for your Notes App
2. Jenkins installed and running on http://localhost:8080
3. GitHub webhook secret configured

## 🔧 Setup Steps

### 1. GitHub Repository Setup
```bash
# Create GitHub repository at: https://github.com/new
# Repository name: notes-app (or your preferred name)
# Make it public or private as needed

# Clone and push your code
git remote add origin https://github.com/YOURUSERNAME/notes-app.git
git branch -M main
git push -u origin main
```

### 2. Jenkins Configuration
```bash
# Import the GitHub job configuration
# Go to Jenkins → New Item → Pipeline
# Use configuration from: jenkins/notes-app-github-job.xml
```

### 3. GitHub Webhook Setup
```bash
# Go to GitHub Repository → Settings → Webhooks
# Add webhook with:
# URL: http://your-jenkins-server:8080/github-webhook/
# Content Type: application/json
# Events: Push, Pull Request
```

### 4. Jenkins Plugins Required
- GitHub Plugin
- Pipeline Plugin  
- Credentials Plugin
- AWS CLI Plugin

### 5. AWS Credentials in Jenkins
```bash
# Jenkins → Manage Jenkins → Credentials → Global
# Add AWS Access Key and Secret Key
# ID: aws-credentials
```

## ✅ Testing the Pipeline
1. Push code changes to GitHub
2. Jenkins should automatically trigger build
3. Check build logs at: http://localhost:8080/job/notes-app/

## 🎯 Benefits of GitHub Integration
- No AWS CodeCommit account limitations
- Better collaboration features
- Free for public repositories
- Excellent Jenkins integration
- Webhook triggers work perfectly

## 🛠️ Troubleshooting
- Ensure Jenkins has internet access
- Check webhook delivery in GitHub settings
- Verify AWS credentials in Jenkins
- Check firewall settings for webhook access

Your complete CI/CD pipeline works identically with GitHub! 🎉
'''
        
        with open('GITHUB-SETUP-GUIDE.md', 'w') as f:
            f.write(instructions)
            
        self.log("✅ Setup instructions created: GITHUB-SETUP-GUIDE.md")
        return True

    def setup_complete_github_integration(self):
        """Setup complete GitHub integration"""
        self.log("🚀 Setting up GitHub Integration for Jenkins CI/CD")
        
        results = {}
        
        # Step 1: Check Git status
        results['Git Status'] = self.check_git_status()
        
        # Step 2: Create webhook configuration
        results['Webhook Config'] = self.create_github_webhook_config()
        
        # Step 3: Update Jenkinsfile for GitHub
        results['Jenkinsfile Update'] = self.update_jenkinsfile_for_github()
        
        # Step 4: Create Jenkins job config
        results['Jenkins Job Config'] = self.create_jenkins_job_config()
        
        # Step 5: Create setup instructions
        results['Setup Instructions'] = self.create_setup_instructions()
        
        # Summary
        self.log("\n" + "="*60)
        self.log("GITHUB INTEGRATION SETUP SUMMARY")
        self.log("="*60)
        
        success_count = sum(1 for result in results.values() if result)
        total_count = len(results)
        
        for component, success in results.items():
            status = "✅ SUCCESS" if success else "❌ FAILED"  
            self.log(f"{component:<20} {status}")
        
        self.log("="*60)
        self.log(f"SUCCESS RATE: {success_count}/{total_count} ({(success_count/total_count)*100:.1f}%)")
        
        if success_count >= 4:
            self.log("\n🎉 GITHUB INTEGRATION SETUP COMPLETE!")
            self.log("\n📋 NEXT STEPS:")
            self.log("1. Create GitHub repository")
            self.log("2. Push your code to GitHub")
            self.log("3. Setup Jenkins with GitHub integration")
            self.log("4. Configure GitHub webhook")
            self.log("5. Test the complete CI/CD pipeline")
            self.log("\n📖 See GITHUB-SETUP-GUIDE.md for detailed instructions")
        else:
            self.log("\n⚠️  Some components failed. Check errors above.")
        
        return success_count >= 4


def main():
    """Main function"""
    github_setup = GitHubIntegrationSetup()
    success = github_setup.setup_complete_github_integration()
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
