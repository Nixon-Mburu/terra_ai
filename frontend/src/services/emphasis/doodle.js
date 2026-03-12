/**
 * Doodle Tool Module
 * Handles freehand drawing and doodle functionality
 */

/**
 * Get doodle tool color
 */
export const getDoodleColor = () => {
  return '#9B59B6' // Purple
}

/**
 * Get cursor style for doodle tool
 */
export const getDoodleCursor = () => {
  return 'crosshair' // Crosshair for freehand drawing
}

/**
 * Get doodle tool instructions
 */
export const getDoodleInstructions = () => {
  return 'Click and drag to draw freehand annotations'
}

/**
 * Get doodle tool info
 */
export const getDoodleInfo = () => {
  return {
    label: 'Draw freehand annotations',
    color: '#9B59B6',
    icon: 'penIcon'
  }
}

/**
 * Smooth a freehand path to reduce jitter
 * Uses simple point reduction algorithm
 * @param {Array} points - Array of {x, y} points
 * @param {number} tolerance - Smoothing tolerance (default: 2)
 * @returns {Array} Smoothed points
 */
export const smoothPath = (points, tolerance = 2) => {
  if (points.length < 3) return points

  const simplified = [points[0]]

  for (let i = 1; i < points.length - 1; i++) {
    const prev = simplified[simplified.length - 1]
    const curr = points[i]
    const next = points[i + 1]

    // Calculate distance from current point to line between prev and next
    const distance = Math.abs(
      (next.y - prev.y) * curr.x -
      (next.x - prev.x) * curr.y +
      next.x * prev.y -
      next.y * prev.x
    ) / Math.sqrt(
      Math.pow(next.y - prev.y, 2) + Math.pow(next.x - prev.x, 2)
    )

    // Keep point if distance is greater than tolerance
    if (distance > tolerance) {
      simplified.push(curr)
    }
  }

  simplified.push(points[points.length - 1])
  return simplified
}

/**
 * Create a doodle path object
 * @param {Array} points - Array of {x, y} points
 * @param {string} toolType - Type of drawing tool
 * @returns {Object} Doodle path object
 */
export const createDoodlePath = (points, toolType) => {
  const smoothedPoints = smoothPath(points, 2)
  
  return {
    id: Date.now(),
    points: smoothedPoints,
    color: getDoodleColor(),
    type: toolType,
    createdAt: new Date().toISOString()
  }
}

/**
 * Generate SVG path data from points
 * @param {Array} points - Array of {x, y} points
 * @param {string} type - Type of drawing (doodle, circle, etc)
 * @returns {string} SVG path data
 */
export const generatePathData = (points, type = 'doodle') => {
  if (!points || points.length === 0) return ''

  // Standard polyline for doodle
  return `M ${points.map(p => `${p.x},${p.y}`).join(' L ')}`
}

/**
 * Validate doodle path for rendering
 * @param {Object} doodlePath - The doodle path object
 * @returns {boolean} Whether the doodle path is valid
 */
export const isValidDoodlePath = (doodlePath) => {
  return (
    doodlePath &&
    doodlePath.id &&
    doodlePath.points &&
    Array.isArray(doodlePath.points) &&
    doodlePath.points.length > 1 &&
    doodlePath.color
  )
}

/**
 * Export doodle paths to SVG string
 * @param {Array} doodlePaths - Array of doodle path objects
 * @returns {string} SVG content as string
 */
export const exportDoodlesToSVG = (doodlePaths) => {
  if (!doodlePaths || doodlePaths.length === 0) return ''

  let svgContent = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 600">'

  doodlePaths.forEach(path => {
    const pathData = generatePathData(path.points, path.type)
    svgContent += `<path d="${pathData}" stroke="${path.color}" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round" />`
  })

  svgContent += '</svg>'
  return svgContent
}

/**
 * Find all occurrences of a specific word in text with positioning info
 * Measures word positions relative to container using actual rendering
 * @param {string} text - The text to search
 * @param {string} word - The word to find
 * @param {HTMLElement} containerElement - The DOM container element with the text
 * @returns {Array} Array of word position objects with {start, end, top, left, width, height}
 */
export const findWordPositions = (text, word, containerElement) => {
  if (!text || !word || !containerElement) return []

  const positions = []
  
  try {
    // Get container bounds for reference
    const containerRect = containerElement.getBoundingClientRect()
    const containerScrollTop = containerElement.scrollTop || 0
    const containerScrollLeft = containerElement.scrollLeft || 0

    let searchIndex = 0

    // Find all occurrences of the word
    while (true) {
      const index = text.indexOf(word, searchIndex)
      if (index === -1) break

      try {
        // Create a walker to traverse text nodes
        const walker = document.createTreeWalker(
          containerElement,
          NodeFilter.SHOW_TEXT,
          null,
          false
        )

        let node
        let accumulatedLength = 0
        let wordFound = false

        // Walk through text nodes to find the word
        while (node = walker.nextNode()) {
          const nodeText = node.textContent
          const nodeLength = nodeText.length
          const nodeStart = accumulatedLength
          const nodeEnd = accumulatedLength + nodeLength

          // Check if word spans in this node
          if (nodeEnd > index && nodeStart <= index) {
            // Word starts in this node
            const wordStartInNode = index - nodeStart
            const range = document.createRange()
            
            // Set range to start of word
            range.setStart(node, wordStartInNode)
            
            // Set end - might be in this node or next
            const wordEndInText = index + word.length
            if (nodeEnd >= wordEndInText) {
              // Word ends in this node
              range.setEnd(node, wordStartInNode + word.length)
            } else {
              // Word continues to next node(s)
              range.setEnd(node, nodeLength)
            }

            // Get bounding box
            const rect = range.getBoundingClientRect()
            
            // For multi-line words, use the first line position
            if (rect && rect.width > 0) {
              positions.push({
                start: index,
                end: index + word.length,
                top: Math.round(rect.top - containerRect.top + containerScrollTop),
                left: Math.round(rect.left - containerRect.left + containerScrollLeft),
                width: Math.round(rect.width),
                height: Math.round(rect.height || 18),
                wordIndex: positions.length
              })
              
              wordFound = true
              break
            }
          }

          accumulatedLength = nodeEnd
        }

      } catch (e) {
        console.warn('Error measuring word position:', e)
      }

      searchIndex = index + 1
    }

  } catch (e) {
    console.error('Error in findWordPositions:', e)
  }

  return positions
}

/**
 * Check if a doodle path intersects with any word positions
 * @param {Object} path - Doodle path object with points array
 * @param {Array} wordPositions - Array of word position objects
 * @returns {number|null} Index of intersected word position, or null if none
 */
export const checkWordIntersection = (path, wordPositions) => {
  if (!path || !path.points || path.points.length < 2) return null
  if (!wordPositions || wordPositions.length === 0) return null

  const pathPoints = path.points
  const tolerance = 15 // Pixel tolerance for detecting intersection

  // Check each word position
  for (const [posIndex, pos] of wordPositions.entries()) {
    // Check if any point in the doodle path is within the word's bounding box
    for (const point of pathPoints) {
      if (
        point.x >= pos.left - tolerance &&
        point.x <= pos.left + pos.width + tolerance &&
        point.y >= pos.top - tolerance &&
        point.y <= pos.top + pos.height + tolerance
      ) {
        return posIndex
      }
    }
  }

  return null
}

/**
 * Delete words from text by their start and end positions
 * @param {string} text - The original text
 * @param {Array} wordPositions - Array of word position objects to delete
 * @returns {string} Text with words removed and spacing cleaned up
 */
export const deleteWordsFromText = (text, wordPositions) => {
  if (!text || !wordPositions || wordPositions.length === 0) return text

  // Sort positions by start index (descending) to maintain indices when deleting
  const sortedPositions = [...wordPositions].sort((a, b) => b.start - a.start)

  let updatedText = text

  // Delete from end to start to preserve indices
  for (const pos of sortedPositions) {
    const before = updatedText.substring(0, pos.start)
    const after = updatedText.substring(pos.end)
    
    // Clean up extra spaces
    updatedText = (before + after).replace(/  +/g, ' ').trim()
  }

  return updatedText
}

/**
 * Track which words have been doodled on
 * @param {Set} doodledSet - Set of doodled word indices
 * @param {number} newIndex - New word index to add
 * @returns {Set} Updated set of doodled indices
 */
export const addDoodledWord = (doodledSet, newIndex) => {
  const updated = new Set(doodledSet)
  updated.add(newIndex)
  return updated
}

/**
 * Check if all target words have been doodled
 * @param {Set} doodledSet - Set of doodled word indices
 * @param {number} targetCount - Total number of word instances to doodle
 * @returns {boolean} True if all words have been doodled
 */
export const allWordsDoodled = (doodledSet, targetCount = 2) => {
  return doodledSet.size >= targetCount
}

/**
 * Reset doodle tracking for a word
 * @returns {Set} Empty set for tracking
 */
export const resetDoodleTracking = () => {
  return new Set()
}
