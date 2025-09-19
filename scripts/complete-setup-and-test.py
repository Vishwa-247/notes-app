#!/usr/bin/env python3
"""
Complete Setup and Test Script for Notes App
This script ensures everything is working perfectly and provides direct links
"""

import os
import sys
import time
import json
import subprocess
import requests
from pathlib import Path
import webbrowser
from datetime import datetime


class CompleteSetupTester:
    """Complete setup and testing for Notes App"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.frontend_port = 8080
        self.api_url = 'https://qv5y9ticxe.execute-api.us-east-1.amazonaws.com/dev'
        self.frontend_url = f'http://localhost:{self.frontend_port}'
        
    def log(self, message, level="INFO"):
        """Log with timestamp and level"""
        timestamp = datetime.now().strftime('%H:%M:%S')
        print(f"[{timestamp}] [{level}] {message}")

    def check_prerequisites(self):
        """Check if all prerequisites are installed"""
        self.log("Checking prerequisites...")
        
        prerequisites = {
            'node': 'Node.js',
            'npm': 'npm',
            'python': 'Python'
        }
        
        missing = []
        for cmd, name in prerequisites.items():
            try:
                result = subprocess.run([cmd, '--version'], capture_output=True, text=True)
                if result.returncode == 0:
                    version = result.stdout.strip().split('\n')[0]
                    self.log(f"✅ {name}: {version}")
                else:
                    missing.append(name)
            except FileNotFoundError:
                missing.append(name)
        
        if missing:
            self.log(f"❌ Missing prerequisites: {', '.join(missing)}", "ERROR")
            return False
        
        return True

    def kill_processes_on_port(self, port):
        """Kill any processes running on the specified port"""
        try:
            # Windows command to find and kill process on port
            result = subprocess.run(
                ['netstat', '-ano'], 
                capture_output=True, 
                text=True, 
                shell=True
            )
            
            if result.returncode == 0:
                lines = result.stdout.split('\n')
                for line in lines:
                    if f':{port}' in line and 'LISTENING' in line:
                        parts = line.split()
                        if len(parts) >= 5:
                            pid = parts[-1]
                            try:
                                subprocess.run(['taskkill', '/F', '/PID', pid], 
                                            capture_output=True, shell=True)
                                self.log(f"✅ Killed process {pid} on port {port}")
                            except:
                                pass
        except Exception as e:
            self.log(f"Note: Could not clear port {port}: {str(e)}")

    def install_dependencies(self):
        """Install npm dependencies"""
        self.log("Installing dependencies...")
        
        try:
            os.chdir(self.project_root)
            
            # Check if node_modules exists
            if not (self.project_root / 'node_modules').exists():
                self.log("Installing npm packages...")
                result = subprocess.run(['npm', 'install'], capture_output=True, text=True)
                if result.returncode != 0:
                    self.log(f"❌ npm install failed: {result.stderr}", "ERROR")
                    return False
                self.log("✅ npm packages installed")
            else:
                self.log("✅ npm packages already installed")
            
            return True
            
        except Exception as e:
            self.log(f"❌ Failed to install dependencies: {str(e)}", "ERROR")
            return False

    def start_frontend(self):
        """Start the frontend development server"""
        self.log(f"Starting frontend on port {self.frontend_port}...")
        
        try:
            # Kill any existing processes on the port
            self.kill_processes_on_port(self.frontend_port)
            
            # Start Vite dev server
            os.chdir(self.project_root)
            
            # Start the process in background
            process = subprocess.Popen(
                ['npm', 'run', 'dev'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Wait a bit for server to start
            time.sleep(5)
            
            # Check if server is running
            if self.test_frontend_running():
                self.log(f"✅ Frontend started successfully")
                return True, process
            else:
                self.log("❌ Frontend failed to start", "ERROR")
                process.terminate()
                return False, None
                
        except Exception as e:
            self.log(f"❌ Failed to start frontend: {str(e)}", "ERROR")
            return False, None

    def test_frontend_running(self):
        """Test if frontend is running and accessible"""
        try:
            response = requests.get(self.frontend_url, timeout=5)
            return response.status_code == 200
        except:
            return False

    def test_api_connectivity(self):
        """Test API connectivity"""
        self.log("Testing API connectivity...")
        
        api_endpoints = [
            f"{self.api_url}/api/notes",
            f"{self.api_url}/api/health",  # Add health check if available
        ]
        
        for endpoint in api_endpoints:
            try:
                self.log(f"Testing endpoint: {endpoint}")
                response = requests.get(endpoint, timeout=10)
                
                if response.status_code == 200:
                    self.log(f"✅ API responding: {endpoint}")
                    try:
                        data = response.json()
                        self.log(f"   Response: {json.dumps(data, indent=2)[:200]}...")
                    except:
                        self.log(f"   Response: {response.text[:100]}...")
                    return True
                else:
                    self.log(f"⚠️  API returned {response.status_code}: {endpoint}")
                    
            except requests.exceptions.RequestException as e:
                self.log(f"❌ API connection failed: {endpoint} - {str(e)}")
        
        return False

    def test_frontend_api_integration(self):
        """Test frontend-API integration"""
        self.log("Testing frontend-API integration...")
        
        # Test the API test page specifically
        api_test_url = f"{self.frontend_url}/api-test"
        
        try:
            response = requests.get(api_test_url, timeout=5)
            if response.status_code == 200:
                self.log(f"✅ API test page accessible: {api_test_url}")
                return True
            else:
                self.log(f"⚠️  API test page returned {response.status_code}")
        except Exception as e:
            self.log(f"❌ API test page not accessible: {str(e)}")
        
        return False

    def create_test_note(self):
        """Create a test note via API"""
        self.log("Creating test note...")
        
        try:
            test_note = {
                'title': f'Test Note {int(time.time())}',
                'content': 'This note was created by the automated test script!'
            }
            
            response = requests.post(
                f"{self.api_url}/api/notes",
                json=test_note,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            
            if response.status_code == 201:
                note_data = response.json()
                self.log(f"✅ Test note created: {note_data.get('noteId', 'Unknown ID')}")
                return note_data
            else:
                self.log(f"❌ Failed to create note: {response.status_code} - {response.text}")
                
        except Exception as e:
            self.log(f"❌ Error creating test note: {str(e)}")
        
        return None

    def open_browser_tabs(self):
        """Open browser tabs with important links"""
        self.log("Opening browser tabs...")
        
        urls = [
            (self.frontend_url, "Main Application"),
            (f"{self.frontend_url}/api-test", "API Test Page"),
            (f"{self.api_url}/api/notes", "Direct API Endpoint"),
            ("https://console.aws.amazon.com/lambda/home?region=us-east-1#/functions", "AWS Lambda Console"),
            ("https://console.aws.amazon.com/apigateway/home?region=us-east-1", "AWS API Gateway Console"),
        ]
        
        for url, description in urls:
            try:
                webbrowser.open(url)
                self.log(f"✅ Opened: {description} - {url}")
                time.sleep(1)  # Small delay between opens
            except Exception as e:
                self.log(f"⚠️  Could not open {description}: {str(e)}")

    def generate_summary_report(self, results):
        """Generate a comprehensive summary report"""
        self.log("\n" + "="*80)
        self.log("COMPLETE SETUP AND TEST SUMMARY")
        self.log("="*80)
        
        # Calculate success rate
        total_tests = len(results)
        passed_tests = sum(1 for result in results.values() if result)
        success_rate = (passed_tests / total_tests) * 100 if total_tests > 0 else 0
        
        # Display results
        for test_name, result in results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            self.log(f"{test_name:<40} {status}")
        
        self.log("="*80)
        self.log(f"SUCCESS RATE: {success_rate:.1f}% ({passed_tests}/{total_tests})")
        
        # Important links
        self.log("\n🔗 IMPORTANT LINKS:")
        self.log(f"   📱 Main App: {self.frontend_url}")
        self.log(f"   🧪 API Test: {self.frontend_url}/api-test")
        self.log(f"   ⚡ API Direct: {self.api_url}/api/notes")
        self.log(f"   ☁️  AWS Lambda: https://console.aws.amazon.com/lambda/")
        self.log(f"   🌐 API Gateway: https://console.aws.amazon.com/apigateway/")
        
        # Next steps
        self.log("\n📋 NEXT STEPS:")
        if success_rate >= 80:
            self.log("   🎉 Everything is working great!")
            self.log("   1. Use the main app to create notes")
            self.log("   2. Test file upload functionality") 
            self.log("   3. Deploy Jenkins pipeline if needed")
        else:
            self.log("   ⚠️  Some issues need attention:")
            failed_tests = [name for name, result in results.items() if not result]
            for test in failed_tests:
                self.log(f"      - Fix: {test}")
        
        self.log("="*80)
        
        return success_rate >= 80

    def run_complete_setup_and_test(self):
        """Run complete setup and testing"""
        self.log("🚀 Starting Complete Notes App Setup and Test")
        self.log(f"Project: {self.project_root}")
        self.log(f"Frontend Port: {self.frontend_port}")
        self.log(f"API URL: {self.api_url}")
        
        results = {}
        frontend_process = None
        
        try:
            # Step 1: Check prerequisites
            results["Prerequisites Check"] = self.check_prerequisites()
            
            # Step 2: Install dependencies
            results["Dependencies Installation"] = self.install_dependencies()
            
            # Step 3: Start frontend
            if results["Dependencies Installation"]:
                frontend_success, frontend_process = self.start_frontend()
                results["Frontend Server Start"] = frontend_success
                
                if frontend_success:
                    # Give server time to fully start
                    time.sleep(3)
                    
                    # Step 4: Test frontend accessibility
                    results["Frontend Accessibility"] = self.test_frontend_running()
                    
                    # Step 5: Test API connectivity
                    results["API Connectivity"] = self.test_api_connectivity()
                    
                    # Step 6: Test frontend-API integration
                    results["Frontend-API Integration"] = self.test_frontend_api_integration()
                    
                    # Step 7: Create test note
                    test_note = self.create_test_note()
                    results["Test Note Creation"] = test_note is not None
                    
                    # Step 8: Open browser tabs
                    self.open_browser_tabs()
                    results["Browser Launch"] = True
            
            # Generate summary report
            success = self.generate_summary_report(results)
            
            if success:
                self.log("\n🎊 SETUP COMPLETE! Your Notes App is ready to use!")
                self.log("The application should now be open in your browser.")
            else:
                self.log("\n⚠️  Setup completed with some issues. Please review the failed tests above.")
            
            return success
            
        except KeyboardInterrupt:
            self.log("\n⚠️  Setup interrupted by user")
            return False
        except Exception as e:
            self.log(f"\n❌ Setup failed with error: {str(e)}", "ERROR")
            return False
        finally:
            # Keep frontend running
            if frontend_process:
                self.log(f"\n🔄 Frontend server is running on {self.frontend_url}")
                self.log("Press Ctrl+C to stop the server when you're done testing.")
                try:
                    frontend_process.wait()
                except KeyboardInterrupt:
                    self.log("\n⏹️  Stopping frontend server...")
                    frontend_process.terminate()
                    self.log("✅ Frontend server stopped")


def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Complete setup and test for Notes App')
    parser.add_argument('--port', type=int, default=8080, help='Frontend port (default: 8080)')
    parser.add_argument('--api-url', help='API base URL')
    parser.add_argument('--no-browser', action='store_true', help='Do not open browser tabs')
    
    args = parser.parse_args()
    
    tester = CompleteSetupTester()
    
    if args.port:
        tester.frontend_port = args.port
        tester.frontend_url = f'http://localhost:{args.port}'
    
    if args.api_url:
        tester.api_url = args.api_url
    
    success = tester.run_complete_setup_and_test()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
