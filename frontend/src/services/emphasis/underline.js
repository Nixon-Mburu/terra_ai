/**
 * Underline Tool Module
 * Handles underlining functionality for text emphasis
 */

/**
 * Calculate the underline border style
 */
export const getUnderlineStyle = (annotation) => {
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
    borderBottom: '2px solid #0000FF', // Blue underline
    background: 'transparent'
  }

  return baseStyle
}

/**
 * Get cursor style for underline tool
 */
export const getUnderlineCursor = () => {
  return 'text' // Text selection cursor
}

/**
 * Get underline tool color
 */
export const getUnderlineColor = () => {
  return '#0000FF' // Blue
}

/**
 * Get underline tool instructions
 */
export const getUnderlineInstructions = () => {
  return 'Select text to underline key requirements'
}

/**
 * Get underline tool info
 */
export const getUnderlineInfo = () => {
  return {
    label: 'Underline key requirements',
    color: '#0000FF',
    icon: 'underlineIcon'
  }
}
