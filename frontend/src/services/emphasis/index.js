/**
 * Emphasis Module - Main Export
 * Aggregates all annotation and drawing utilities
 * Distributes logic across: highlight.js, underline.js, circle.js, doodle.js
 */

import * as highlightModule from './highlight.js'
import * as underlineModule from './underline.js'
import * as circleModule from './circle.js'
import * as doodleModule from './doodle.js'

/**
 * Get cursor style based on tool type
 */
export const getCursorStyle = (toolType, isActive = true) => {
  if (!isActive) return 'default'
  
  const cursors = {
    highlight: highlightModule.getHighlightCursor(),
    underline: underlineModule.getUnderlineCursor(),
    circle: circleModule.getCircleCursor(),
    doodle: doodleModule.getDoodleCursor()
  }
  return cursors[toolType] || 'default'
}

/**
 * Get the visual color for each tool type
 */
export const getToolColor = (toolType) => {
  const colors = {
    highlight: highlightModule.getHighlightColor(),
    underline: underlineModule.getUnderlineColor(),
    circle: circleModule.getCircleColor(),
    doodle: doodleModule.getDoodleColor()
  }
  return colors[toolType] || colors.highlight
}

/**
 * Get styling for annotation based on type
 * @param {Object} annotation - The annotation object
 * @returns {Object} Style object for the annotation
 */
export const getAnnotationStyle = (annotation) => {
  switch (annotation.type) {
    case 'highlight':
      return highlightModule.getHighlightStyle(annotation)
    case 'underline':
      return underlineModule.getUnderlineStyle(annotation)
    case 'circle':
      return circleModule.getCircleStyle(annotation)
    default:
      return {}
  }
}

/**
 * Create an annotation object from text selection
 * @param {Range} range - The DOM range of selected text
 * @param {HTMLElement} container - The container element
 * @param {string} toolType - Type of annotation (highlight, underline, circle)
 * @returns {Object} Annotation object with positioning and styling info
 */
export const createAnnotation = (range, container, toolType) => {
  const rect = range.getBoundingClientRect()
  const containerRect = container.getBoundingClientRect()

  return {
    id: Date.now(),
    text: range.toString(),
    type: toolType,
    top: rect.top - containerRect.top,
    left: rect.left - containerRect.left,
    width: rect.width,
    height: rect.height,
    startOffset: range.startOffset,
    endOffset: range.endOffset,
    createdAt: new Date().toISOString()
  }
}

/**
 * Validate annotation for rendering
 * @param {Object} annotation - The annotation object
 * @returns {boolean} Whether the annotation is valid
 */
export const isValidAnnotation = (annotation) => {
  return (
    annotation &&
    annotation.id &&
    annotation.type &&
    typeof annotation.top === 'number' &&
    typeof annotation.left === 'number' &&
    annotation.width > 0 &&
    annotation.height > 0
  )
}

/**
 * Get helpful instructions for each tool
 */
export const getToolInstructions = (toolType) => {
  const instructions = {
    highlight: highlightModule.getHighlightInstructions(),
    underline: underlineModule.getUnderlineInstructions(),
    circle: circleModule.getCircleInstructions(),
    doodle: doodleModule.getDoodleInstructions()
  }
  return instructions[toolType] || 'Select a tool to begin'
}

/**
 * Get tool information for UI display
 */
export const TOOL_INFO = {
  highlight: highlightModule.getHighlightInfo(),
  underline: underlineModule.getUnderlineInfo(),
  circle: circleModule.getCircleInfo(),
  doodle: doodleModule.getDoodleInfo()
}

/**
 * Export doodle-specific functions
 */
export const createDoodlePath = doodleModule.createDoodlePath
export const generatePathData = doodleModule.generatePathData
export const isValidDoodlePath = doodleModule.isValidDoodlePath
export const smoothPath = doodleModule.smoothPath
export const exportDoodlesToSVG = doodleModule.exportDoodlesToSVG

/**
 * Export circle-specific functions
 */
export const calculateCircleFromPoints = circleModule.calculateCircleFromPoints
export const isCirclePath = circleModule.isCirclePath

/**
 * Export highlight-specific functions
 */
export const getHighlightBackground = highlightModule.getHighlightBackground

/**
 * Calculate distance between two points
 * Useful for detecting if user is trying to draw a circle
 * @param {Object} p1 - Point {x, y}
 * @param {Object} p2 - Point {x, y}
 * @returns {number} Distance between points
 */
export const calculateDistance = (p1, p2) => {
  return Math.sqrt(Math.pow(p2.x - p1.x, 2) + Math.pow(p2.y - p1.y, 2))
}

/**
 * Convert annotation to exportable format
 * Useful for saving/sending annotations
 * @param {Array} annotations - Array of annotation objects
 * @returns {Array} Exportable annotation data
 */
export const exportAnnotations = (annotations) => {
  return annotations.map(ann => ({
    text: ann.text,
    type: ann.type,
    createdAt: ann.createdAt
  }))
}

/**
 * Clear all annotations and doodles
 * Helper function for reset functionality
 * @param {Function} setAnnotations - State setter for annotations
 * @param {Function} setDoodlePaths - State setter for doodle paths
 */
export const clearAllMarkups = (setAnnotations, setDoodlePaths) => {
  setAnnotations([])
  setDoodlePaths([])
}

/**
 * Handle successful annotation creation
 * Provides visual feedback and removes selection
 * @param {Function} callback - Optional callback after annotation
 */
export const handleAnnotationCreated = (toolType, text, callback) => {
  console.log(`Created ${toolType} annotation for: "${text}"`)
  
  // Clear selection for visual feedback
  window.getSelection().removeAllRanges()
  
  // Optional callback
  if (callback) callback()
}
