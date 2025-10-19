
import React from 'react';
import ChatWindow from './components/ChatWindow';

const App: React.FC = () => {
  return (
    <div className="min-h-screen bg-gray-900 text-white flex flex-col items-center justify-center font-sans">
      <div className="w-full max-w-2xl h-screen md:h-[90vh] md:max-h-[800px] flex flex-col border border-gray-700 md:rounded-lg shadow-2xl bg-black">
        <header className="p-4 border-b border-gray-700 flex items-center space-x-3 bg-gray-900/50 md:rounded-t-lg">
           <div className="w-10 h-10 bg-gray-800 border-2 border-gray-600 rounded-full flex items-center justify-center">
            <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6 text-gray-400" viewBox="0 0 20 20" fill="currentColor">
              <path d="M10 9a3 3 0 100-6 3 3 0 000 6zM10 11a6 6 0 00-6 6v1a1 1 0 001 1h10a1 1 0 001-1v-1a6 6 0 00-6-6z" />
            </svg>
          </div>
          <div>
            <h1 className="text-xl font-bold text-white">ShopBot Assistant</h1>
            <p className="text-sm text-gray-400">Your personal shopping helper</p>
          </div>
        </header>
        <ChatWindow />
      </div>
    </div>
  );
};

export default App;
