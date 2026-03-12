/**
 * Whiteboard Tiling System - Cinematic Tile Loading
 * Splits the whiteboard image into 32 tiles (8x4 grid) and loads them
 * gradually with random sequencing and cinematic animations
 */

/**
 * Generate tiles from image
 * @param {number} tileSize - Size of each tile in pixels
 * @param {number} imageWidth - Total image width
 * @param {number} imageHeight - Total image height
 * @returns {Array} Array of tile objects with position and source data
 */
export function generateTiles(tileSize, imageWidth, imageHeight) {
  const tiles = []
  const cols = Math.ceil(imageWidth / tileSize)
  const rows = Math.ceil(imageHeight / tileSize)
  let tileId = 0

  for (let row = 0; row < rows; row++) {
    for (let col = 0; col < cols; col++) {
      const sourceX = col * tileSize
      const sourceY = row * tileSize
      const width = Math.min(tileSize, imageWidth - sourceX)
      const height = Math.min(tileSize, imageHeight - sourceY)

      tiles.push({
        id: tileId++,
        row,
        col,
        x: sourceX,
        y: sourceY,
        width,
        height,
        sourceX,
        sourceY,
        isLoaded: false,
        loadProgress: 0,
        opacity: 0,
        scale: 0.8,
        rotation: Math.random() * 8 - 4 // Random rotation between -4 and 4 degrees
      })
    }
  }

  return tiles
}

/**
 * Fisher-Yates shuffle algorithm for true randomization
 * @param {Array} tiles - Array of tiles to shuffle
 * @returns {Array} Shuffled tiles array
 */
export function shuffleTiles(tiles) {
  const shuffled = [...tiles]
  for (let i = shuffled.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]]
  }
  return shuffled
}

/**
 * Create staggered load sequence with jitter for cinematic effect
 * @param {Array} shuffledTiles - Already shuffled tiles
 * @param {number} totalLoadTime - Total time in milliseconds for all tiles to load
 * @returns {Array} Tiles with loadDelay property added
 */
export function createLoadSequence(shuffledTiles, totalLoadTime = 8000) {
  const PRE_LOAD_DELAY = 2500 // Show placeholders blinking for 2.5 seconds first
  
  const tilesWithTiming = shuffledTiles.map((tile, index) => {
    // Calculate base delay
    const baseDelay = PRE_LOAD_DELAY + (index / shuffledTiles.length) * totalLoadTime
    
    // Add jitter (±20% variation) for more cinematic feel
    const jitterAmount = totalLoadTime * 0.2
    const jitter = (Math.random() - 0.5) * jitterAmount
    
    // Add slight clustering effect - some tiles load faster/slower
    const clusterVariation = Math.random() < 0.3 ? (Math.random() - 0.5) * totalLoadTime * 0.15 : 0
    
    return {
      ...tile,
      loadDelay: Math.max(PRE_LOAD_DELAY, baseDelay + jitter + clusterVariation),
      loadDuration: 600 + Math.random() * 400, // Random duration between 600-1000ms for slower, more cinematic feel
      loadStartTime: null,
      loadEndTime: null
    }
  })

  return tilesWithTiming
}

/**
 * Draw a single tile to canvas with cinematic effects
 * @param {CanvasRenderingContext2D} ctx - Canvas context
 * @param {HTMLImageElement} image - Source image
 * @param {Object} tile - Tile object with position and animation data
 */
export function drawTile(ctx, image, tile) {
  ctx.save()
  
  // Apply transformations based on load progress
  const x = tile.x + (tile.width / 2)
  const y = tile.y + (tile.height / 2)
  
  ctx.translate(x, y)
  
  // Rotation animation
  const rotationAngle = (tile.rotation * Math.PI / 180) * (1 - tile.loadProgress)
  ctx.rotate(rotationAngle)
  
  // Scale animation - starts small and scales up
  const scale = tile.scale + (1 - tile.scale) * tile.loadProgress
  ctx.scale(scale, scale)
  
  // Apply opacity based on load progress
  ctx.globalAlpha = tile.opacity
  
  // Translate back
  ctx.translate(-(tile.width / 2), -(tile.height / 2))
  
  // Draw the tile with source cropping
  ctx.drawImage(
    image,
    tile.sourceX,
    tile.sourceY,
    tile.width,
    tile.height,
    0,
    0,
    tile.width,
    tile.height
  )
  
  ctx.restore()
}

/**
 * Draw placeholder for tile (before loading)
 * @param {CanvasRenderingContext2D} ctx - Canvas context
 * @param {Object} tile - Tile object with position
 * @param {number} currentTime - Current time for animation
 */
export function drawTilePlaceholder(ctx, tile, currentTime) {
  ctx.save()
  
  // Create blinking effect
  const blinkCycle = 600 // 600ms blink cycle
  const blinkPhase = (currentTime % blinkCycle) / blinkCycle
  const blinkOpacity = 0.15 + Math.sin(blinkPhase * Math.PI * 2) * 0.1
  
  // Draw subtle gradient placeholder
  const gradient = ctx.createLinearGradient(tile.x, tile.y, tile.x + tile.width, tile.y + tile.height)
  gradient.addColorStop(0, `rgba(200, 200, 200, ${blinkOpacity * 0.6})`)
  gradient.addColorStop(0.5, `rgba(220, 220, 220, ${blinkOpacity})`)
  gradient.addColorStop(1, `rgba(200, 200, 200, ${blinkOpacity * 0.6})`)
  
  ctx.fillStyle = gradient
  ctx.fillRect(tile.x, tile.y, tile.width, tile.height)
  
  // Draw subtle border
  ctx.strokeStyle = `rgba(180, 180, 180, ${blinkOpacity * 0.4})`
  ctx.lineWidth = 0.5
  ctx.strokeRect(tile.x, tile.y, tile.width, tile.height)
  
  ctx.restore()
}

/**
 * Draw full image to canvas
 * @param {CanvasRenderingContext2D} ctx - Canvas context
 * @param {HTMLImageElement} image - Source image
 */
export function drawFullImage(ctx, image) {
  ctx.globalAlpha = 1
  ctx.drawImage(image, 0, 0)
}

/**
 * Get tile animation style properties for CSS animations
 * @param {Object} tile - Tile object
 * @param {number} loadProgress - Load progress 0-1
 * @returns {Object} Style object for tile
 */
export function getTileAnimationStyle(tile, loadProgress) {
  const scale = tile.scale + (1 - tile.scale) * loadProgress
  const opacity = loadProgress
  const rotation = (tile.rotation * (1 - loadProgress))
  
  return {
    opacity,
    transform: `scale(${scale}) rotate(${rotation}deg)`,
    transition: `all ${tile.loadDuration}ms cubic-bezier(0.34, 1.56, 0.64, 1)`
  }
}

/**
 * Simulate tile loading with callbacks
 * @param {Array} tilesWithTiming - Tiles with timing data
 * @param {Function} onTileLoaded - Callback when each tile loads (receives tile object)
 * @param {Function} onComplete - Callback when all tiles are loaded
 * @returns {Function} Cancel function to stop the loading
 */
export function simulateTileLoading(tilesWithTiming, onTileLoaded, onComplete) {
  const timeouts = []
  let loadedCount = 0

  tilesWithTiming.forEach((tile) => {
    // Schedule tile load start
    const startTimeout = setTimeout(() => {
      const updatedTile = {
        ...tile,
        isLoaded: true,
        loadStartTime: Date.now()
      }
      onTileLoaded(updatedTile)
      loadedCount++

      // Schedule load end (for animation purposes)
      const endTimeout = setTimeout(() => {
        if (loadedCount === tilesWithTiming.length) {
          onComplete()
        }
      }, tile.loadDuration)
      
      timeouts.push(endTimeout)
    }, tile.loadDelay)

    timeouts.push(startTimeout)
  })

  // Return cancel function
  return () => {
    timeouts.forEach(timeout => clearTimeout(timeout))
  }
}

/**
 * Get grid information for tiles
 * @param {Array} tiles - Tile array
 * @param {number} canvasWidth - Canvas width
 * @param {number} canvasHeight - Canvas height
 * @returns {Object} Grid information
 */
export function getTileGridInfo(tiles, canvasWidth, canvasHeight) {
  const maxCol = Math.max(...tiles.map(t => t.col))
  const maxRow = Math.max(...tiles.map(t => t.row))
  const cols = maxCol + 1
  const rows = maxRow + 1

  return {
    totalTiles: tiles.length,
    cols,
    rows,
    avgTileWidth: canvasWidth / cols,
    avgTileHeight: canvasHeight / rows
  }
}

/**
 * Get debug information for a tile
 * @param {Object} tile - Tile object
 * @returns {string} Debug string
 */
export function getTileDebugInfo(tile) {
  return `Tile ${tile.id}: Row ${tile.row}, Col ${tile.col} - Pos(${tile.x}, ${tile.y}) - Size(${tile.width}x${tile.height})`
}

/**
 * Update tile load progress for smooth animation
 * @param {Object} tile - Tile object
 * @param {number} currentTime - Current time in milliseconds
 * @returns {Object} Updated tile with progress
 */
export function updateTileProgress(tile, currentTime) {
  if (!tile.isLoaded) return tile

  if (!tile.loadStartTime) {
    return { ...tile, loadProgress: 0 }
  }

  const elapsed = currentTime - tile.loadStartTime
  const progress = Math.min(elapsed / tile.loadDuration, 1)

  // Easing function - ease-out cubic
  const easedProgress = 1 - Math.pow(1 - progress, 3)

  return {
    ...tile,
    loadProgress: easedProgress,
    opacity: easedProgress
  }
}

/**
 * Get all tiles sorted by load order
 * @param {Array} tiles - Tiles array with timing
 * @returns {Array} Tiles sorted by loadDelay
 */
export function getTilesByLoadOrder(tiles) {
  return [...tiles].sort((a, b) => a.loadDelay - b.loadDelay)
}

/**
 * Calculate tile animation stagger for wave effect
 * @param {Object} tile - Tile object
 * @param {number} waveStrength - Strength of the wave effect (0-1)
 * @returns {number} Additional delay for wave effect
 */
export function calculateWaveStagger(tile, waveStrength = 0.3) {
  // Create a wave pattern based on row and column
  const distance = Math.sqrt(tile.row * tile.row + tile.col * tile.col)
  const maxDistance = Math.sqrt(64 + 16) // Max for 8x4 grid
  return (distance / maxDistance) * 1000 * waveStrength
}

/**
 * Generate particles for tile load effect
 * @param {number} x - X position
 * @param {number} y - Y position
 * @param {number} count - Number of particles
 * @returns {Array} Array of particle objects
 */
export function generateParticles(x, y, count = 8) {
  const particles = []
  for (let i = 0; i < count; i++) {
    const angle = (i / count) * Math.PI * 2
    const velocity = 1.5 + Math.random() * 2
    particles.push({
      x,
      y,
      vx: Math.cos(angle) * velocity,
      vy: Math.sin(angle) * velocity,
      lifetime: 1000, // 1 second total lifetime
      maxLifetime: 1000,
      size: 2 + Math.random() * 2,
      opacity: 0.8,
      color: `hsla(${200 + Math.random() * 60}, 70%, 60%, 0.6)`
    })
  }
  return particles
}

/**
 * Draw particles on canvas
 * @param {CanvasRenderingContext2D} ctx - Canvas context
 * @param {Array} particles - Array of particle objects
 * @param {number} currentTime - Current time
 */
export function drawParticles(ctx, particles, currentTime) {
  particles.forEach((p, index) => {
    // Update particle lifetime
    p.lifetime -= 16 // Approximate delta time
    
    // Update position
    p.x += p.vx
    p.y += p.vy
    
    // Apply gravity
    p.vy += 0.15
    
    // Calculate opacity based on lifetime
    const lifetimeRatio = Math.max(0, p.lifetime / p.maxLifetime)
    const opacity = Math.max(0, lifetimeRatio - 0.3) // Fade out last 30% of life
    
    // Skip if radius would be zero or negative (avoids IndexSizeError)
    const radius = p.size * lifetimeRatio
    if (radius <= 0) {
      return
    }

    // Draw particle
    ctx.save()
    ctx.globalAlpha = opacity
    ctx.fillStyle = p.color
    ctx.beginPath()
    ctx.arc(p.x, p.y, radius, 0, Math.PI * 2)
    ctx.fill()
    ctx.restore()
  })
}
