import requests
import json
import time
import os
import sys
from datetime import datetime


class NotesAPIIntegrationTests:
    """Integration tests for the Notes API deployed on AWS"""
    
    def __init__(self, api_base_url=None):
        """Initialize with API base URL"""
        self.api_base_url = api_base_url or os.environ.get(
            'API_BASE_URL', 
            'https://qv5y9ticxe.execute-api.us-east-1.amazonaws.com/dev'
        )
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        })
        self.created_notes = []  # Track created notes for cleanup

    def log(self, message):
        """Log with timestamp"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        print(f"[{timestamp}] {message}")

    def test_api_health(self):
        """Test if the API is accessible"""
        self.log("Testing API health...")
        try:
            response = self.session.get(f"{self.api_base_url}/api/notes")
            assert response.status_code in [200, 404], f"Expected 200 or 404, got {response.status_code}"
            self.log("✅ API health check passed")
            return True
        except Exception as e:
            self.log(f"❌ API health check failed: {str(e)}")
            return False

    def test_get_all_notes(self):
        """Test getting all notes"""
        self.log("Testing GET /api/notes...")
        try:
            response = self.session.get(f"{self.api_base_url}/api/notes")
            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
            
            data = response.json()
            assert 'notes' in data, "Response should contain 'notes' field"
            assert isinstance(data['notes'], list), "Notes should be a list"
            
            self.log(f"✅ GET /api/notes passed - found {len(data['notes'])} notes")
            return True
        except Exception as e:
            self.log(f"❌ GET /api/notes failed: {str(e)}")
            return False

    def test_create_note(self):
        """Test creating a new note"""
        self.log("Testing POST /api/notes...")
        try:
            note_data = {
                'title': f'Integration Test Note {int(time.time())}',
                'content': 'This note was created during integration testing'
            }
            
            response = self.session.post(
                f"{self.api_base_url}/api/notes",
                json=note_data
            )
            assert response.status_code == 201, f"Expected 201, got {response.status_code}"
            
            created_note = response.json()
            assert 'noteId' in created_note, "Response should contain noteId"
            assert created_note['title'] == note_data['title'], "Title should match"
            assert created_note['content'] == note_data['content'], "Content should match"
            assert 'createdAt' in created_note, "Response should contain createdAt"
            
            # Store for cleanup
            self.created_notes.append(created_note['noteId'])
            
            self.log(f"✅ POST /api/notes passed - created note {created_note['noteId']}")
            return created_note
        except Exception as e:
            self.log(f"❌ POST /api/notes failed: {str(e)}")
            return None

    def test_get_specific_note(self, note_id):
        """Test getting a specific note by ID"""
        self.log(f"Testing GET /api/notes/{note_id}...")
        try:
            response = self.session.get(f"{self.api_base_url}/api/notes/{note_id}")
            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
            
            note = response.json()
            assert note['noteId'] == note_id, "Note ID should match"
            assert 'title' in note, "Note should have title"
            assert 'content' in note, "Note should have content"
            assert 'createdAt' in note, "Note should have createdAt"
            
            self.log(f"✅ GET /api/notes/{note_id} passed")
            return True
        except Exception as e:
            self.log(f"❌ GET /api/notes/{note_id} failed: {str(e)}")
            return False

    def test_update_note(self, note_id):
        """Test updating an existing note"""
        self.log(f"Testing PUT /api/notes/{note_id}...")
        try:
            update_data = {
                'title': f'Updated Test Note {int(time.time())}',
                'content': 'This note was updated during integration testing'
            }
            
            response = self.session.put(
                f"{self.api_base_url}/api/notes/{note_id}",
                json=update_data
            )
            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
            
            updated_note = response.json()
            assert updated_note['noteId'] == note_id, "Note ID should match"
            assert updated_note['title'] == update_data['title'], "Title should be updated"
            assert updated_note['content'] == update_data['content'], "Content should be updated"
            
            self.log(f"✅ PUT /api/notes/{note_id} passed")
            return True
        except Exception as e:
            self.log(f"❌ PUT /api/notes/{note_id} failed: {str(e)}")
            return False

    def test_delete_note(self, note_id):
        """Test deleting a note"""
        self.log(f"Testing DELETE /api/notes/{note_id}...")
        try:
            response = self.session.delete(f"{self.api_base_url}/api/notes/{note_id}")
            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
            
            data = response.json()
            assert 'message' in data, "Response should contain message"
            
            # Verify note is deleted by trying to get it
            get_response = self.session.get(f"{self.api_base_url}/api/notes/{note_id}")
            assert get_response.status_code == 404, "Note should be deleted"
            
            self.log(f"✅ DELETE /api/notes/{note_id} passed")
            return True
        except Exception as e:
            self.log(f"❌ DELETE /api/notes/{note_id} failed: {str(e)}")
            return False

    def test_create_note_validation(self):
        """Test note creation validation"""
        self.log("Testing note creation validation...")
        try:
            # Test missing title
            invalid_data = {'content': 'Missing title'}
            response = self.session.post(
                f"{self.api_base_url}/api/notes",
                json=invalid_data
            )
            assert response.status_code == 400, f"Expected 400 for missing title, got {response.status_code}"
            
            # Test missing content
            invalid_data = {'title': 'Missing content'}
            response = self.session.post(
                f"{self.api_base_url}/api/notes",
                json=invalid_data
            )
            assert response.status_code == 400, f"Expected 400 for missing content, got {response.status_code}"
            
            self.log("✅ Note creation validation passed")
            return True
        except Exception as e:
            self.log(f"❌ Note creation validation failed: {str(e)}")
            return False

    def test_file_upload(self):
        """Test file upload functionality"""
        self.log("Testing file upload...")
        try:
            upload_data = {
                'fileName': 'test-file.txt',
                'fileType': 'text/plain'
            }
            
            response = self.session.post(
                f"{self.api_base_url}/api/upload",
                json=upload_data
            )
            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
            
            upload_response = response.json()
            assert 'uploadUrl' in upload_response, "Response should contain uploadUrl"
            assert 'fileKey' in upload_response, "Response should contain fileKey"
            
            self.log("✅ File upload test passed")
            return True
        except Exception as e:
            self.log(f"❌ File upload test failed: {str(e)}")
            return False

    def test_cors_headers(self):
        """Test CORS headers are present"""
        self.log("Testing CORS headers...")
        try:
            response = self.session.get(f"{self.api_base_url}/api/notes")
            
            required_headers = [
                'access-control-allow-origin',
                'access-control-allow-headers',
                'access-control-allow-methods'
            ]
            
            for header in required_headers:
                assert header in [h.lower() for h in response.headers.keys()], f"Missing CORS header: {header}"
            
            self.log("✅ CORS headers test passed")
            return True
        except Exception as e:
            self.log(f"❌ CORS headers test failed: {str(e)}")
            return False

    def test_error_handling(self):
        """Test error handling for invalid requests"""
        self.log("Testing error handling...")
        try:
            # Test 404 for non-existent note
            response = self.session.get(f"{self.api_base_url}/api/notes/non-existent-id")
            assert response.status_code == 404, f"Expected 404, got {response.status_code}"
            
            # Test 405 for unsupported method
            response = self.session.patch(f"{self.api_base_url}/api/notes")
            assert response.status_code == 405, f"Expected 405, got {response.status_code}"
            
            self.log("✅ Error handling test passed")
            return True
        except Exception as e:
            self.log(f"❌ Error handling test failed: {str(e)}")
            return False

    def cleanup(self):
        """Clean up created notes"""
        self.log("Cleaning up created notes...")
        for note_id in self.created_notes:
            try:
                response = self.session.delete(f"{self.api_base_url}/api/notes/{note_id}")
                if response.status_code == 200:
                    self.log(f"Cleaned up note {note_id}")
                else:
                    self.log(f"Failed to clean up note {note_id}: {response.status_code}")
            except Exception as e:
                self.log(f"Error cleaning up note {note_id}: {str(e)}")

    def run_all_tests(self):
        """Run all integration tests"""
        self.log("Starting Notes API Integration Tests")
        self.log(f"API Base URL: {self.api_base_url}")
        
        results = []
        
        try:
            # Basic connectivity test
            results.append(("API Health", self.test_api_health()))
            
            # Basic CRUD operations
            results.append(("Get All Notes", self.test_get_all_notes()))
            
            # Create a note for testing
            created_note = self.test_create_note()
            results.append(("Create Note", created_note is not None))
            
            if created_note:
                note_id = created_note['noteId']
                
                # Test other operations with the created note
                results.append(("Get Specific Note", self.test_get_specific_note(note_id)))
                results.append(("Update Note", self.test_update_note(note_id)))
                results.append(("Delete Note", self.test_delete_note(note_id)))
            
            # Validation tests
            results.append(("Create Note Validation", self.test_create_note_validation()))
            
            # File upload test
            results.append(("File Upload", self.test_file_upload()))
            
            # CORS and error handling
            results.append(("CORS Headers", self.test_cors_headers()))
            results.append(("Error Handling", self.test_error_handling()))
            
        finally:
            # Cleanup
            self.cleanup()
        
        # Print summary
        self.log("\n" + "="*50)
        self.log("INTEGRATION TEST SUMMARY")
        self.log("="*50)
        
        passed = 0
        total = len(results)
        
        for test_name, result in results:
            status = "✅ PASS" if result else "❌ FAIL"
            self.log(f"{test_name:<25} {status}")
            if result:
                passed += 1
        
        self.log("="*50)
        self.log(f"Total Tests: {total}")
        self.log(f"Passed: {passed}")
        self.log(f"Failed: {total - passed}")
        self.log(f"Success Rate: {(passed/total)*100:.1f}%")
        
        return passed == total


def main():
    """Main function to run integration tests"""
    api_url = sys.argv[1] if len(sys.argv) > 1 else None
    
    tests = NotesAPIIntegrationTests(api_url)
    success = tests.run_all_tests()
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
