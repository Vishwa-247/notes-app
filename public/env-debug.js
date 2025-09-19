// Environment Variable Test
// Run this in browser console to debug environment loading

console.log('🔍 Environment Variable Debug:');
console.log('');

console.log('VITE_API_BASE_URL from import.meta.env:', import.meta.env.VITE_API_BASE_URL);
console.log('All VITE env vars:', Object.keys(import.meta.env).filter(key => key.startsWith('VITE_')));

Object.keys(import.meta.env)
  .filter(key => key.startsWith('VITE_'))
  .forEach(key => {
    console.log(`${key}: ${import.meta.env[key]}`);
  });

// Test API client construction
try {
  const testBaseURL = import.meta.env.VITE_API_BASE_URL || "https://qv5y9ticxe.execute-api.us-east-1.amazonaws.com/Prod";
  console.log('');
  console.log('🎯 Final baseURL that would be used:', testBaseURL);
  console.log('🎯 Should be AWS endpoint, not localhost!');
} catch (e) {
  console.error('Error testing API client:', e);
}
