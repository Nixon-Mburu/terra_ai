/**
 * Highlight Tool Module
 * Handles highlighting functionality for text emphasis
 */

/**
 * Get highlight background color (semi-transparent yellow)
 */
export const getHighlightBackground = () => {
  return 'rgba(255, 255, 0, 0.3)' // Yellow with transparency
}

/**
 * Get highlight styling for annotation based on type
 * @returns {Object} Style object for the highlight annotation
 */
export const getHighlightStyle = (annotation) => {
  const baseStyle = {
    position: 'absolute',
    top: `${annotation.top}px`,
    left: `${annotation.left}px`,
    width: `${annotation.width}px`,
    height: `${annotation.height}px`,
    pointerEvents: 'auto',
    cursor: 'pointer',
    transition: 'all 0.2s ease',
    zIndex: 10,
    background: getHighlightBackground(),
    borderRadius: '4px'
  }

  return baseStyle
}

/**
 * Get cursor style for highlight tool
 */
export const getHighlightCursor = () => {
  return 'text' // Text selection cursor
}

/**
 * Get highlight tool color
 */
export const getHighlightColor = () => {
  return '#FFFF00' // Yellow
}

/**
 * Get highlight tool instructions
 */
export const getHighlightInstructions = () => {
  return 'Select text to highlight important details'
}

/**
 * Get highlight tool info
 */
export const getHighlightInfo = () => {
  return {
    label: 'Highlight important details',
    color: '#FFFF00',
    icon: 'highlightIcon'
  }
}
