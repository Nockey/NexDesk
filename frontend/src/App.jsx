import { useState, useEffect } from 'react';
// Note: We don't import 'style.css' here because main.jsx already does it.

function App() {
  const [backendMessage, setBackendMessage] = useState('');
  const [loading, setLoading] = useState(true);

  // This hook runs once when the component loads
  useEffect(() => {
    // Fetch data from our FastAPI backend
    fetch('http://127.0.0.1:8000/') // This is the backend server address
      .then(response => {
        if (!response.ok) {
          throw new Error('Network response was not ok');
        }
        return response.json();
      })
      .then(data => {
        setBackendMessage(data.message); // Set the message from the API
        setLoading(false);
      })
      .catch(error => {
        console.error('There was a problem with the fetch operation:', error);
        setBackendMessage('Failed to connect to backend.');
        setLoading(false);
      });
  }, []); // The empty array [] means this effect runs only once

  return (
    <div className="flex items-center justify-center min-h-screen bg-gray-900 text-white">
      <div className="text-center p-8 bg-gray-800 rounded-lg shadow-2xl max-w-md mx-auto">
        
        {/* Simple Logo/Icon */}
        <svg className="w-16 h-16 mx-auto mb-4 text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
        </svg>
        
        <h1 className="text-4xl font-bold text-blue-400 mb-4">NexDesk</h1>
        
        <p className="text-xl text-gray-300 mb-6">Frontend is running.</p>
        
        <div className="bg-gray-700 p-4 rounded-lg">
          <p className="text-lg font-medium text-gray-200">Backend Status:</p>
          {loading ? (
            <p className="text-yellow-400 animate-pulse">Connecting...</p>
          ) : (
            <p className="text-green-400 font-bold">{backendMessage}</p>
          )}
        </div>
      </div>
    </div>
  );
}

export default App;

