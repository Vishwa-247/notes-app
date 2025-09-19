// Test environment variables loading
console.log('Testing environment variables...');
console.log('');

// Simulate how Vite loads environment variables
import { readFileSync } from 'fs';
import { join } from 'path';

const projectRoot = process.cwd();

// Check which env files exist
const envFiles = ['.env.local', '.env.development.local', '.env.development', '.env'];

console.log('🔍 Checking environment files:');
envFiles.forEach(file => {
  const filePath = join(projectRoot, file);
  try {
    const content = readFileSync(filePath, 'utf8');
    console.log(`✅ ${file} exists`);
    
    // Extract VITE_API_BASE_URL
    const match = content.match(/VITE_API_BASE_URL=(.+)/);
    if (match) {
      console.log(`   VITE_API_BASE_URL: ${match[1]}`);
    }
  } catch (e) {
    console.log(`❌ ${file} not found`);
  }
});
