import React from 'react';
import type { Messagee } from '../../src/types';

interface MessageProps {
  message: Messagee;
}

const Message: React.FC<MessageProps> = ({ message }) => {
  return (
    <div className={`flex ${message.isUser ? 'justify-end' : 'justify-start'}`}>
      <div
        className={`max-w-3/4 rounded-lg p-3 ${
          message.isUser ? 'bg-blue-600 text-white' : 'bg-gray-700 text-gray-100'
        }`}
      >
        {message.text}
      </div>
    </div>
  );
};

export default Message;