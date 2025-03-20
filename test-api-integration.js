// Test script to verify API communication
const axios = require('axios');

// Create a simple API client
const api = axios.create({
  baseURL: 'http://localhost:8000',
  timeout: 5000,
  headers: {
    'Content-Type': 'application/json',
    'Accept': 'application/json'
  }
});

async function testBackendConnection() {
  console.log('Testing backend API connection...');
  
  try {
    // Test root endpoint
    const rootResponse = await api.get('/');
    console.log('Root endpoint response:', rootResponse.data);
    
    // Test albums endpoint
    const albumsResponse = await api.get('/albums');
    console.log('Albums endpoint response status:', albumsResponse.status);
    console.log('Albums count:', albumsResponse.data.total);
    
    // Test scrape endpoint
    const cutoffDate = '2025-03-01';
    console.log(`Testing scrape endpoint with cutoff date: ${cutoffDate}`);
    const scrapeResponse = await api.post('/scrape', { 
      cutoff_date: cutoffDate,
      apple_music: true
    });
    console.log('Scrape endpoint response:', scrapeResponse.data);
    
    console.log('✅ All API tests passed!');
    return true;
  } catch (error) {
    console.error('❌ API test failed!');
    
    if (error.response) {
      console.error('Error response:', {
        status: error.response.status,
        data: error.response.data
      });
    } else if (error.request) {
      console.error('No response received. Is the backend server running?');
    } else {
      console.error('Error setting up request:', error.message);
    }
    
    return false;
  }
}

// Run the test
testBackendConnection()
  .then(success => {
    if (success) {
      console.log('API communication test completed successfully.');
    } else {
      console.log('API communication test failed. See errors above.');
    }
  })
  .catch(err => {
    console.error('Unexpected error in test script:', err);
  }); 