/**
 * Apple Music Embed Validator
 * 
 * This script tests if the Apple Music embed is properly configured and working.
 * It can be run in a browser console to help debug embed issues.
 */

(function() {
  console.log('🎵 Apple Music Embed Validator');
  console.log('------------------------------');
  
  // Sample embed IDs for testing
  const testIds = [
    {
      name: 'Nite - Wrath and Ruin',
      id: '1785928823'
    },
    {
      name: 'Metallica - Master of Puppets',
      id: '1426838482'
    }
  ];
  
  // Function to generate an Apple Music embed code
  function generateEmbedCode(albumId) {
    if (!albumId) return '';
    
    return `<iframe allow="autoplay *; encrypted-media *; fullscreen *; clipboard-write" 
            frameborder="0" 
            height="450" 
            style="width:100%;max-width:660px;overflow:hidden;border-radius:10px;" 
            sandbox="allow-forms allow-popups allow-same-origin allow-scripts allow-storage-access-by-user-activation allow-top-navigation-by-user-activation" 
            src="https://embed.music.apple.com/us/album/${albumId}"></iframe>`;
  }
  
  // Function to check if an iframe is loaded correctly
  function checkIframe(iframe) {
    return new Promise((resolve) => {
      // If iframe is already loaded
      if (iframe.contentDocument && iframe.contentDocument.readyState === 'complete') {
        resolve(true);
        return;
      }
      
      // Otherwise wait for load
      iframe.onload = () => resolve(true);
      iframe.onerror = () => resolve(false);
      
      // Set a timeout in case neither event fires
      setTimeout(() => resolve(false), 5000);
    });
  }
  
  // Test each embed ID
  async function testEmbeds() {
    console.log('Testing Apple Music embeds...');
    
    // Clear any existing test containers
    const existingContainer = document.getElementById('apple-music-test-container');
    if (existingContainer) {
      document.body.removeChild(existingContainer);
    }
    
    // Create container for test iframes
    const container = document.createElement('div');
    container.id = 'apple-music-test-container';
    container.style.position = 'fixed';
    container.style.bottom = '0';
    container.style.right = '0';
    container.style.width = '400px';
    container.style.height = '300px';
    container.style.backgroundColor = 'rgba(0,0,0,0.8)';
    container.style.color = 'white';
    container.style.padding = '10px';
    container.style.zIndex = '9999';
    container.style.overflow = 'auto';
    
    const heading = document.createElement('h3');
    heading.textContent = 'Apple Music Embed Tests';
    heading.style.margin = '0 0 10px 0';
    container.appendChild(heading);
    
    const closeButton = document.createElement('button');
    closeButton.textContent = '✕';
    closeButton.style.position = 'absolute';
    closeButton.style.top = '5px';
    closeButton.style.right = '5px';
    closeButton.style.cursor = 'pointer';
    closeButton.style.backgroundColor = 'transparent';
    closeButton.style.border = 'none';
    closeButton.style.color = 'white';
    closeButton.onclick = () => document.body.removeChild(container);
    container.appendChild(closeButton);
    
    document.body.appendChild(container);
    
    // Test each ID
    for (const test of testIds) {
      console.log(`Testing ${test.name} (ID: ${test.id})`);
      
      // Create test result element
      const testElement = document.createElement('div');
      testElement.style.marginBottom = '15px';
      testElement.style.padding = '10px';
      testElement.style.backgroundColor = 'rgba(255,255,255,0.1)';
      testElement.style.borderRadius = '5px';
      
      const testName = document.createElement('p');
      testName.textContent = test.name;
      testName.style.fontWeight = 'bold';
      testName.style.margin = '0 0 5px 0';
      testElement.appendChild(testName);
      
      const testId = document.createElement('p');
      testId.textContent = `ID: ${test.id}`;
      testId.style.margin = '0 0 5px 0';
      testId.style.fontSize = '0.8em';
      testElement.appendChild(testId);
      
      const statusElement = document.createElement('p');
      statusElement.textContent = 'Testing...';
      statusElement.style.margin = '5px 0';
      testElement.appendChild(statusElement);
      
      container.appendChild(testElement);
      
      // Generate embed code and add to page (hidden)
      const embedCode = generateEmbedCode(test.id);
      const tempDiv = document.createElement('div');
      tempDiv.style.width = '100%';
      tempDiv.style.height = '100px';
      tempDiv.style.overflow = 'hidden';
      tempDiv.innerHTML = embedCode;
      testElement.appendChild(tempDiv);
      
      // Get the iframe and check if it loads
      const iframe = tempDiv.querySelector('iframe');
      if (!iframe) {
        statusElement.textContent = '❌ Failed: No iframe created';
        statusElement.style.color = 'red';
        console.error(`Failed to create iframe for ${test.name}`);
        continue;
      }
      
      // Check if iframe loads correctly
      try {
        const iframeLoaded = await checkIframe(iframe);
        
        if (iframeLoaded) {
          statusElement.textContent = '✅ Success: Embed loads correctly';
          statusElement.style.color = 'lightgreen';
          console.log(`✅ ${test.name} embed loads correctly`);
        } else {
          statusElement.textContent = '❌ Failed: Embed did not load';
          statusElement.style.color = 'red';
          console.error(`❌ ${test.name} embed failed to load`);
        }
      } catch (error) {
        statusElement.textContent = `❌ Error: ${error.message}`;
        statusElement.style.color = 'red';
        console.error(`Error testing ${test.name}:`, error);
      }
    }
    
    console.log('------------------------------');
    console.log('Testing complete. Check the visual results in the page.');
  }
  
  // Run the tests
  testEmbeds();
  
  // Return utility functions that can be used in the console
  return {
    generateEmbedCode,
    testEmbeds,
    testIds
  };
})(); 