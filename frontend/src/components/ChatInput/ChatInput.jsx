import { useState } from 'react';
import { HiOutlinePaperAirplane } from 'react-icons/hi2';
import './ChatInput.css';

function ChatInput({ onSend, disabled = false }) {
  const [value, setValue] = useState('');
  const [error, setError] = useState('');

  function submitMessage() {
    const trimmed = value.trim();
    if (!trimmed) {
      setError('Please enter your placement goal or question first.');
      return;
    }
    setError('');
    onSend(trimmed);
    setValue('');
  }

  function handleSubmit(event) {
    event.preventDefault();
    submitMessage();
  }

  function handleKeyDown(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      submitMessage();
    }
  }

  return (
    <form className="chat-input-form" onSubmit={handleSubmit} noValidate>
      {error && (
        <p className="chat-input-error" role="alert">
          {error}
        </p>
      )}
      <div className="chat-input-box">
        <label htmlFor="assistant-chat-input" className="sr-only">
          Message PrepMate AI
        </label>
        <input
          id="assistant-chat-input"
          type="text"
          className="chat-text-input"
          placeholder="Tell me what you want to achieve..."
          value={value}
          onChange={(event) => {
            setValue(event.target.value);
            if (error) setError('');
          }}
          onKeyDown={handleKeyDown}
          disabled={disabled}
          autoComplete="off"
        />
        <button
          type="submit"
          className="pm-btn pm-btn-primary chat-send-btn"
          disabled={disabled}
          aria-label="Send message"
        >
          <HiOutlinePaperAirplane aria-hidden="true" />
          <span className="chat-send-label">Send</span>
        </button>
      </div>
    </form>
  );
}

export default ChatInput;
