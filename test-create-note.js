// Test script to check note creation
console.log('Testing note creation...');

// Test API endpoint directly
const apiUrl = 'https://qv5y9ticxe.execute-api.us-east-1.amazonaws.com/Prod/api/notes';

const testData = {
    title: 'Test Note from Script',
    body: 'This is a test note to verify the API is working'
};

fetch(apiUrl, {
    method: 'POST',
    headers: {
        'Content-Type': 'application/json',
    },
    body: JSON.stringify(testData)
})
.then(response => {
    console.log('Response status:', response.status);
    console.log('Response headers:', response.headers);
    return response.json();
})
.then(data => {
    console.log('Success:', data);
})
.catch(error => {
    console.error('Error:', error);
});
