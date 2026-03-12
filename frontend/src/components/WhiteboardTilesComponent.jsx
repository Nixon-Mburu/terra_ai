import { useState, useEffect, useRef } from 'react'
import whiteboardRender from '../assets/whiteboard/whiteboard_render.png'
import {
  generateTiles,
  shuffleTiles,
  createLoadSequence,
  drawTile,
  drawTilePlaceholder,
  drawFullImage,
  simulateTileLoading,
  updateTileProgress,
  drawParticles,
  generateParticles
} from '../services/whiteboard/whiteboard'

export default function WhiteboardTilesComponent({ isVisible = false }) {
  const [tiles, setTiles] = useState([])
  const [loadedTiles, setLoadedTiles] = useState(new Map())
  const [isComplete, setIsComplete] = useState(false)
  const [isLoading, setIsLoading] = useState(true)
  const [loadProgress, setLoadProgress] = useState(0)
  const canvasRef = useRef(null)
  const imageRef = useRef(null)
  const loadCancelRef = useRef(null)
  const animationFrameRef = useRef(null)
  const loadedTilesRef = useRef(new Map())
  const startTimeRef = useRef(null)
  const containerRef = useRef(null)
  const particlesRef = useRef([])
  
  // Exact image dimensions
  const IMAGE_WIDTH = 622
  const IMAGE_HEIGHT = 928
  const TILE_SIZE = 155.5 // 622/4 = 155.5 (4 columns)
  const TILES_PER_ROW = 4
  const TILES_PER_COL = 6

  // Initialize whiteboard tiles
  useEffect(() => {
    if (!isVisible) return

    const image = new Image()
    image.onload = () => {
      imageRef.current = image
      
      // Generate tiles for 622x928 image (4 columns x 6 rows = 24 tiles)
      const generatedTiles = generateTiles(TILE_SIZE, IMAGE_WIDTH, IMAGE_HEIGHT)
      
      // Shuffle for random load order
      const shuffled = shuffleTiles(generatedTiles)
      
      // Create staggered load sequence (20-25 seconds total for cinematic effect)
      const withTiming = createLoadSequence(shuffled, 20000)
      
      setTiles(withTiming)
      setIsLoading(true)
      setIsComplete(false)
      loadedTilesRef.current.clear()
      setLoadedTiles(new Map())
      setLoadProgress(0)
      startTimeRef.current = Date.now()

      // Simulate tile loading
      loadCancelRef.current = simulateTileLoading(
        withTiming,
        (tile) => {
          loadedTilesRef.current.set(tile.id, tile)
          setLoadedTiles(new Map(loadedTilesRef.current))
          setLoadProgress(loadedTilesRef.current.size / withTiming.length)
        },
        () => {
          setIsComplete(true)
          setIsLoading(false)
          setLoadProgress(1)
        }
      )
    }
    
    image.src = whiteboardRender

    return () => {
      if (loadCancelRef.current) {
        loadCancelRef.current()
      }
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current)
      }
    }
  }, [isVisible])

  // Animate tiles on canvas
  useEffect(() => {
    if (!canvasRef.current || !imageRef.current || tiles.length === 0) return

    const canvas = canvasRef.current
    const ctx = canvas.getContext('2d')

    const animate = () => {
      const currentTime = Date.now()
      const elapsedTime = currentTime - startTimeRef.current
      const loadProgress = Math.min(elapsedTime / 22500, 1) // Total animation time
      
      // Progressive blur effect - starts blurred, becomes sharp
      const blurAmount = Math.max(0, 6 * (1 - loadProgress))
      
      // Dynamic camera pan/zoom effect
      const zoomAmount = 1 + loadProgress * 0.05 // Subtle zoom in
      const panX = (Math.sin(loadProgress * Math.PI * 2) * 5) // Subtle pan
      const panY = (Math.cos(loadProgress * Math.PI * 2) * 3)
      
      // Clear canvas
      ctx.fillStyle = '#f5f5f5'
      ctx.fillRect(0, 0, canvas.width, canvas.height)
      
      // Apply canvas transform for zoom and pan
      ctx.save()
      ctx.translate(canvas.width / 2 + panX, canvas.height / 2 + panY)
      ctx.scale(zoomAmount, zoomAmount)
      ctx.translate(-canvas.width / 2, -canvas.height / 2)
      
      // Apply progressive blur via filter
      ctx.filter = `blur(${blurAmount}px)`

      // Draw all tiles - placeholders for unloaded, actual tiles for loaded
      tiles.forEach((tile) => {
        if (loadedTilesRef.current.has(tile.id)) {
          const loadedTile = loadedTilesRef.current.get(tile.id)
          const updatedTile = updateTileProgress(loadedTile, currentTime)
          drawTile(ctx, imageRef.current, updatedTile)
          
          // Generate particles when tile loads
          if (!updatedTile.particlesCreated && updatedTile.loadProgress > 0.2) {
            const newParticles = generateParticles(
              tile.x + tile.width / 2,
              tile.y + tile.height / 2,
              8
            )
            particlesRef.current.push(...newParticles)
            updatedTile.particlesCreated = true
          }
        } else {
          // Draw blinking placeholder for tiles waiting to load
          drawTilePlaceholder(ctx, tile, currentTime)
        }
      })
      
      // Reset filter before drawing particles
      ctx.filter = 'none'
      ctx.restore()
      
      // Draw particles (outside transform for screen-space effect)
      drawParticles(ctx, particlesRef.current, currentTime)
      
      // Remove dead particles
      particlesRef.current = particlesRef.current.filter(p => p.lifetime > 0)

      // Draw full image when complete
      if (isComplete) {
        ctx.globalAlpha = 1
        ctx.filter = 'none'
        drawFullImage(ctx, imageRef.current)
      }

      // Continue animating
      animationFrameRef.current = requestAnimationFrame(animate)
    }

    animationFrameRef.current = requestAnimationFrame(animate)

    return () => {
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current)
      }
    }
  }, [tiles, isComplete, loadedTiles])

  if (!isVisible) return null

  return (
    <div
      ref={containerRef}
      style={{
        width: '100%',
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        backgroundColor: '#f5f5f5',
        position: 'relative',
        overflow: 'auto',
        padding: '1rem'
      }}
    >
      {/* Loading indicator */}
      {isLoading && !isComplete && (
        <div
          style={{
            position: 'absolute',
            top: '1.5rem',
            right: '1.5rem',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'flex-end',
            gap: '0.8rem',
            backgroundColor: 'rgba(0, 0, 0, 0.8)',
            color: '#fff',
            padding: '1.2rem 1.6rem',
            borderRadius: '12px',
            fontFamily: 'Gabarito, sans-serif',
            fontSize: '0.85rem',
            zIndex: 100,
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(255,255,255,0.1)'
          }}
        >
          <div style={{ fontSize: '0.9rem', fontWeight: 600 }}>Loading Diagram...</div>
          <div
            style={{
              fontSize: '0.8rem',
              opacity: 0.9,
              display: 'flex',
              gap: '0.5rem',
              alignItems: 'center'
            }}
          >
            <span>Tiles: {loadedTiles.size} / {tiles.length}</span>
            <span style={{ opacity: 0.6 }}>({Math.round(loadProgress * 100)}%)</span>
          </div>
          
          {/* Animated progress bar */}
          <div
            style={{
              width: '180px',
              height: '3px',
              backgroundColor: 'rgba(255,255,255,0.2)',
              borderRadius: '2px',
              overflow: 'hidden',
              marginTop: '0.4rem'
            }}
          >
            <div
              style={{
                height: '100%',
                width: `${loadProgress * 100}%`,
                backgroundColor: '#4CAF50',
                transition: 'width 0.2s ease-out',
                borderRadius: '2px',
                boxShadow: '0 0 8px rgba(76, 175, 80, 0.6)'
              }}
            />
          </div>
        </div>
      )}

      {/* Canvas displaying tiles - fill entire container */}
      <canvas
        ref={canvasRef}
        width={IMAGE_WIDTH}
        height={IMAGE_HEIGHT}
        style={{
          width: '100%',
          height: '100%',
          imageRendering: 'auto',
          filter: isLoading ? 'drop-shadow(0 8px 16px rgba(0, 0, 0, 0.1))' : 'none',
          transition: 'filter 0.3s ease',
          display: 'block'
        }}
      />

      {/* Completion message */}
      {isComplete && (
        <div
          style={{
            position: 'absolute',
            top: '1.5rem',
            right: '1.5rem',
            backgroundColor: 'rgba(76, 175, 80, 0.95)',
            color: '#fff',
            padding: '1rem 1.4rem',
            borderRadius: '12px',
            fontFamily: 'Gabarito, sans-serif',
            fontSize: '0.9rem',
            fontWeight: 500,
            animation: 'fadeInSlideDown 0.6s cubic-bezier(0.34, 1.56, 0.64, 1)',
            zIndex: 100,
            display: 'flex',
            alignItems: 'center',
            gap: '0.8rem',
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(255,255,255,0.3)',
            boxShadow: '0 8px 16px rgba(0, 0, 0, 0.2)'
          }}
        >
          <span style={{ fontSize: '1.2rem' }}>✓</span>
          <span>Engineering diagram loaded</span>
        </div>
      )}

      <style>{`
        @keyframes fadeInSlideDown {
          from {
            opacity: 0;
            transform: translateY(-12px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }
      `}</style>
    </div>
  )
}

