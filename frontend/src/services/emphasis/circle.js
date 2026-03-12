/**
 * Circle Tool Module
 * Handles circle annotation functionality for text emphasis
 */

/**
 * Get circle border style
 */
export const getCircleStyle = (annotation) => {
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
    border: '2px solid #4ECDC4', // Teal circle
    borderRadius: '4px', // Slightly rounded box instead of circle
    background: 'transparent',
    boxShadow: '0 0 0 2px rgba(78, 205, 196, 0.1)'
  }

  return baseStyle
}

/**
 * Get cursor style for circle tool
 */
export const getCircleCursor = () => {
  return 'text' // Text selection cursor (not cell)
}

/**
 * Get circle tool color
 */
export const getCircleColor = () => {
  return '#4ECDC4' // Teal
}

/**
 * Get circle tool instructions
 */
export const getCircleInstructions = () => {
  return 'Select text to circle critical features'
}

/**
 * Get circle tool info
 */
export const getCircleInfo = () => {
  return {
    label: 'Circle critical features',
    color: '#4ECDC4',
    icon: 'circleIcon'
  }
}
