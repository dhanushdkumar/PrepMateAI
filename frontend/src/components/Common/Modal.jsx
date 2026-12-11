import { useEffect } from 'react';
import { HiOutlineXMark } from 'react-icons/hi2';
import './Modal.css';

function Modal({ isOpen, title, subtitle, onClose, children, footer }) {
  useEffect(() => {
    if (!isOpen) return undefined;

    function handleKeyDown(event) {
      if (event.key === 'Escape') {
        onClose();
      }
    }

    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  return (
    <div
      className="pm-modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="pm-modal-title"
      onClick={onClose}
    >
      <div className="pm-modal pm-card" onClick={(event) => event.stopPropagation()}>
        <div className="pm-modal-header">
          <div>
            <h2 id="pm-modal-title" className="pm-modal-title">
              {title}
            </h2>
            {subtitle && <p className="pm-modal-subtitle">{subtitle}</p>}
          </div>
          <button
            type="button"
            className="pm-modal-close"
            onClick={onClose}
            aria-label="Close modal"
          >
            <HiOutlineXMark />
          </button>
        </div>

        <div className="pm-modal-body">{children}</div>

        {footer && <div className="pm-modal-footer">{footer}</div>}
      </div>
    </div>
  );
}

export default Modal;
