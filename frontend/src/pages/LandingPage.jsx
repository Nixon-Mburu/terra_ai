import { useState, useEffect, useRef } from 'react'
import '../styles/LandingLayout.css'
import emptyLand from '../assets/background.jpg'
import logo from '../assets/logo.png'
import menuIcon from '../assets/menu_icon.png'
import aiIcon from '../assets/ai_icon.png'
import whiteboardIcon from '../assets/whiteboard_icon.png'
import sendIcon from '../assets/send_icon.png'
import voiceModeIcon from '../assets/voice_mode.png'
import penIcon from '../assets/pen_mode.png'
import highlightIcon from '../assets/highlight.png'
import underlineIcon from '../assets/underline.png'
import circleIcon from '../assets/circle.png'
import createProjectIcon from '../assets/create_project.png'
import noteLoadingGif from '../assets/note_loading.gif'
import responseLoadingGif from '../assets/response_loading.gif'
import listeningGif from '../assets/listening.gif'
import imageLoadingGif from '../assets/image_loading.gif'
import textBurstGif from '../assets/text_burst.gif'
import textRedesignGif from '../assets/text_redesign.gif'
import whiteboardRender from '../assets/whiteboard/whiteboard_render.png'
import FormCard from '../components/FormCard'
import OutputCard from '../components/OutputCard'
import WhiteboardTilesComponent from '../components/WhiteboardTilesComponent'
import { subscribeToProgress } from '../services/progressStream'
import { chatWithLandEngineer } from '../services/engineer_script'
import { playVoiceResponse } from '../services/voice_reponse'
import { voiceInputManager } from '../services/voice_input'
import * as emphasizer from '../services/emphasis'
import {
  findWordPositions,
  checkWordIntersection,
  deleteWordsFromText,
  addDoodledWord,
  allWordsDoodled,
  resetDoodleTracking
} from '../services/emphasis/doodle'

// Per-tab conversation persistence key
const CONVERSATION_STORAGE_KEY = 'terraai_conversation_v1'

// Image mapping for preloaded chat images using import.meta.glob
const imageModules = import.meta.glob('../assets/preloaded_chat_images/*.{jpg,jpeg}', { eager: true })

const imageMap = {}
for (const path in imageModules) {
  const fileName = path.split('/').pop()
  imageMap[fileName] = imageModules[path].default
}

export default function LandingPage({ onGenerateDesign, projectData }) {
  const [formData, setFormData] = useState({
    projectIdea: '',
    projectName: '',
    projectType: 'school',
    budget: 500000,
    projectSize: 1,
    sustainability: 'standard',
    location: '',
    lat: 0,
    lon: 0,
    buildingType: 'residential',
    ecoFeatures: 'solar',
  })
  const [isLoading, setIsLoading] = useState(false)
  const [mode, setMode] = useState('project-cards')
  const [menuOpen, setMenuOpen] = useState(false)
  const [chatMessages, setChatMessages] = useState([])
  const [chatInput, setChatInput] = useState('')
  const [chatLoading, setChatLoading] = useState(false)
  const [messageImages, setMessageImages] = useState({})
  const [notesContent, setNotesContent] = useState('')
  const [displayedNotesContent, setDisplayedNotesContent] = useState('')
  const [notesLoading, setNotesLoading] = useState(false)
  const [displayedChatContent, setDisplayedChatContent] = useState({})
  const [penMode, setPenMode] = useState(false)
  const [penTool, setPenTool] = useState(null) // No tool selected initially
  const [hoveredTool, setHoveredTool] = useState(null)
  const [selectedTextRange, setSelectedTextRange] = useState(null)
  const [selectedText, setSelectedText] = useState('')
  const [showCreateProject, setShowCreateProject] = useState(false)
  const [projectName, setProjectName] = useState('')
  const [projectId, setProjectId] = useState()
  const [userName, setUserName] = useState('')
  const [annotations, setAnnotations] = useState([])
  const [aiNotes, setAiNotes] = useState({}) // Maps annotation ID to AI note and insight
  const [hoveredAnnotationId, setHoveredAnnotationId] = useState(null)
  const [isSelecting, setIsSelecting] = useState(false)
  const [isDoodling, setIsDoodling] = useState(false)
  const [doodlePaths, setDoodlePaths] = useState([])
  const [currentPath, setCurrentPath] = useState([])
  const [doodledWords, setDoodledWords] = useState(new Set()) // Track which "Kangaru" instances are doodled
  const [burstAnimations, setBurstAnimations] = useState([]) // Track burst animations to display
  const [showRedesignAnimation, setShowRedesignAnimation] = useState(false) // Show redesign gif during deletion
  const [isTextRearranging, setIsTextRearranging] = useState(false) // Trigger text rearrange animation
  const [demoComplete, setDemoComplete] = useState(false)
  const [openingMessageTyped, setOpeningMessageTyped] = useState('')
  const [isVoiceListening, setIsVoiceListening] = useState(false)
  const [voiceTranscript, setVoiceTranscript] = useState('')
  const [imagesLoadingStates, setImagesLoadingStates] = useState({})
  const [isCurrentInputVoice, setIsCurrentInputVoice] = useState(false)
  const [restoredFromStorage, setRestoredFromStorage] = useState(false)
  const [imagesReadyToShow, setImagesReadyToShow] = useState({})
  const [latestProgressMessage, setLatestProgressMessage] = useState('')
  const [isThinking, setIsThinking] = useState(false)
  const canvasRef = useRef(null)
  const notesTextRef = useRef(null)
  const chatEndRef = useRef(null)
  const chatInputRef = useRef(null)
  const progressUnsubscribe = useRef(null)

  const handleInputChange = (e) => {
    const { name, value } = e.target
    setFormData(prev => ({
      ...prev,
      [name]: value
    }))
  }

  const handleSliderChange = (e) => {
    const { name, value } = e.target
    setFormData(prev => ({
      ...prev,
      [name]: parseFloat(value)
    }))
  }

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && e.ctrlKey) {
      handleSubmit(e)
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()

    if (isLoading) return
    setIsLoading(true)

    // Reset and start listening to backend progress stream
    setLatestProgressMessage('')
    setIsThinking(true)
    if (progressUnsubscribe.current) {
      progressUnsubscribe.current()
      progressUnsubscribe.current = null
    }
    progressUnsubscribe.current = subscribeToProgress((data) => {
      try {
        const message = data && data.message
        if (!message) return
        setLatestProgressMessage(message)
      } catch (err) {
        console.warn('Failed to parse progress message:', err)
      }
    })

    try {
      // DEMO PATCH: hardcode a Turkana region scan for a solar plant
      // Approximate bounding box around Turkana County, Kenya
      const turkanaRegion = {
        min_lat: 2.0,
        max_lat: 4.5,
        min_lon: 35.0,
        max_lon: 36.5,
        buffer_km: 10
      }

      // Kick off background analysis stream so the AI-thinking card
      // can show what the engine is doing in real time.
      fetch('/api/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(turkanaRegion)
      }).catch(err => {
        console.warn('Background /api/analyze failed (progress stream only):', err)
      })

      const response = await fetch('/api/find-best-locations', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(turkanaRegion)
      })

      if (!response.ok) {
        throw new Error('Backend regional scan failed')
      }

      const result = await response.json()
      if (!result.success || !result.best_location) {
        throw new Error(result.error || 'No suitable location found in Turkana region')
      }

      const best = result.best_location
      const lat = best.location.latitude
      const lon = best.location.longitude
      const bufferKm = best.buffer_km || turkanaRegion.buffer_km
      const locationsAnalyzed = result.search_parameters?.locations_analyzed || 3

      // Shape data for DesignPage / SiteAnalyticsPage
      const designData = {
        lat,
        lon,
        bufferKm,
        buffer_km: bufferKm,
        location: formData.location || 'Turkana Solar Corridor',
        projectName: formData.projectName || 'Turkana Solar Farm',
        projectType: formData.projectType || 'energy',
        siteAssessment: best,
        locationsAnalyzed
      }

      // Persist for direct loads / refreshes
      localStorage.setItem('designData', JSON.stringify(designData))

      // Bubble up to App so it can set projectData and navigate to the design view
      if (onGenerateDesign) {
        onGenerateDesign(designData)
      }
    } catch (error) {
      console.error('Find Where To Build error:', error)
      alert(`❌ ${error.message}`)
    } finally {
      setIsLoading(false)
      setIsThinking(false)
      if (progressUnsubscribe.current) {
        progressUnsubscribe.current()
        progressUnsubscribe.current = null
      }
    }
  }

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('en-KE', {
      style: 'currency',
      currency: 'KES',
      maximumFractionDigits: 0,
    }).format(value)
  }

  useEffect(() => {
    // Auto-focus the chat input when component mounts
    if (chatInputRef.current) {
      chatInputRef.current.focus()
    }

    let delayTimer

    // Try to restore conversation state for this browser tab
    let restored = false
    try {
      if (typeof window !== 'undefined') {
        const stored = window.sessionStorage.getItem(CONVERSATION_STORAGE_KEY)
        if (stored) {
          const parsed = JSON.parse(stored)
          if (Array.isArray(parsed.chatMessages) && parsed.chatMessages.length > 0) {
            setChatMessages(parsed.chatMessages)
          }
          if (typeof parsed.notesContent === 'string') {
            setNotesContent(parsed.notesContent)
            setDisplayedNotesContent(parsed.displayedNotesContent || parsed.notesContent)
          }
          if (parsed.projectId) setProjectId(parsed.projectId)
          if (parsed.projectName) setProjectName(parsed.projectName)
          if (parsed.userName) setUserName(parsed.userName)
          restored = true
        }
      }
    } catch (err) {
      console.warn('Failed to restore conversation from sessionStorage:', err)
    }

    setRestoredFromStorage(restored)

    if (!restored) {
      // Fallback: new session – generate initial project ID and initial assistant message
      setProjectId(`PROJ-${Date.now().toString().slice(-8)}`)
      setChatMessages([
        {
          role: 'assistant',
          content: 'What do you wanna build?'
        }
      ])
      setOpeningMessageTyped('')
    }

    return () => {
      if (delayTimer) clearTimeout(delayTimer)
    }
  }, [])

  // Handle opening "What do you wanna build?" typing animation with 5.5s delay
  useEffect(() => {
    const fullText = 'What do you wanna build?'
    // Start with empty text so only the cursor is visible
    setOpeningMessageTyped('')

    let typeTimer
    const delayTimer = setTimeout(() => {
      let index = 0

      typeTimer = setInterval(() => {
        if (index <= fullText.length) {
          setOpeningMessageTyped(fullText.substring(0, index))
          index++
        } else {
          clearInterval(typeTimer)
        }
      }, 80)
    }, 5500)

    return () => {
      clearTimeout(delayTimer)
      if (typeTimer) clearInterval(typeTimer)
    }
  }, [])

  // Handle text selection for annotations (optimized for speed)
  const handleTextSelect = (e) => {
    // Debounce and optimize for immediate feedback
    const selection = window.getSelection()
    if (selection.rangeCount === 0) {
      if (penMode) {
        setSelectedTextRange(null)
        setSelectedText('')
      }
      return
    }
    
    const text = selection.toString().trim()
    
    // Only track selection if pen mode is active
    if (!penMode) {
      setSelectedTextRange(null)
      setSelectedText('')
      return
    }
    
    if (text.length === 0) {
      setSelectedTextRange(null)
      setSelectedText('')
      return
    }
    
    try {
      const range = selection.getRangeAt(0)
      // Store a cloned range to preserve the selection even after selection is cleared
      const clonedRange = range.cloneRange()
      
      console.log('Text selected, storing range:', {
        text,
        rangeStart: clonedRange.startContainer,
        rangeEnd: clonedRange.endContainer
      })
      
      setSelectedTextRange(clonedRange)
      setSelectedText(text)
    } catch (error) {
      console.warn('Error getting selection:', error)
    }
  }
  
  // Apply annotation to selected text
  const applyAnnotation = (toolType) => {
    console.log('applyAnnotation called with:', toolType)
    console.log('selectedTextRange:', selectedTextRange)
    console.log('selectedText:', selectedText)
    console.log('notesTextRef.current:', notesTextRef.current)
    
    if (!selectedTextRange || !selectedText || !notesTextRef.current) {
      console.warn('Missing required data for annotation')
      return
    }
    
    // Verify text is still selected and hasn't changed
    const selection = window.getSelection()
    const currentSelection = selection.toString().trim()
    
    console.log('Current selection:', currentSelection)
    console.log('Expected selection:', selectedText)
    
    if (currentSelection !== selectedText) {
      console.warn('Selected text has changed, cancelling annotation')
      return
    }
    
    try {
      const annotation = emphasizer.createAnnotation(selectedTextRange, notesTextRef.current, toolType)
      console.log('Created annotation:', annotation)
      console.log(`Applied ${toolType} to: "${selectedText}"`)
      
      // Generate AI note based on selected text and tool type
      const aiNote = generateAiNote(selectedText, toolType)
      
      setAnnotations(prev => {
        const updated = [...prev, annotation]
        console.log('Updated annotations:', updated)
        return updated
      })
      
      // Add AI note for this annotation
      setAiNotes(prev => ({
        ...prev,
        [annotation.id]: aiNote
      }))
      
      // Clear selection
      window.getSelection().removeAllRanges()
      setSelectedTextRange(null)
      setSelectedText('')
    } catch (error) {
      console.error('Error applying annotation:', error)
    }
  }

  // Generate AI note based on selected text and tool type
  const generateAiNote = (text, toolType) => {
    const aiNoteTemplates = {
      highlight: {
        insight: "Key insight highlighted",
        note: `This highlighted text about "${text.substring(0, 30)}..." is crucial for the site analysis and will be emphasized in my final recommendation.`
      },
      underline: {
        insight: "Important emphasis",
        note: `Underlining "${text.substring(0, 30)}..." emphasizes its critical role in determining the optimal site selection criteria.`
      },
      circle: {
        insight: "Analysis focus area",
        note: `This circled section on "${text.substring(0, 30)}..." represents key factors I'm considering for comprehensive site evaluation.`
      }
    }
    
    return aiNoteTemplates[toolType] || aiNoteTemplates.highlight
  }

  // Get positions of all "Kangaru" words in the current notes text using modular function
  const getKangaruPositions = () => {
    const text = displayedNotesContent || notesContent
    if (!text || !notesTextRef.current) return []
    
    // Use modular findWordPositions from doodle.js - pass DOM element for accurate measurement
    return findWordPositions(text, 'Kangaru', notesTextRef.current)
  }

  // Process doodle and check for word deletions using modular functions
  const processDoodleForDeletion = (newDoodlePath) => {
    const kangaruPositions = getKangaruPositions()
    console.log('Kangaru positions found:', kangaruPositions)
    
    if (kangaruPositions.length === 0) {
      console.warn('No Kangaru positions found')
      return
    }
    
    // Use modular checkWordIntersection from doodle.js
    const intersectedWordIndex = checkWordIntersection(newDoodlePath, kangaruPositions)
    console.log('Intersection check result:', intersectedWordIndex, newDoodlePath)
    
    if (intersectedWordIndex !== null) {
      console.log('Word doodled at index:', intersectedWordIndex)
      
      // Mark this word instance as doodled using modular function
      const newDoodledWords = addDoodledWord(doodledWords, intersectedWordIndex)
      setDoodledWords(newDoodledWords)
      
      // Add burst animation at this location
      const pos = kangaruPositions[intersectedWordIndex]
      console.log('Adding burst animation at:', pos)
      
      setBurstAnimations(prev => [...prev, {
        id: Date.now() + Math.random(),
        top: pos.top,
        left: pos.left + pos.width / 2,
        createdAt: Date.now()
      }])
      
      // Check if both instances are doodled using modular function
      if (allWordsDoodled(newDoodledWords, 2)) {
        console.log('Both words doodled, deleting...')
        // Delete both instances after a short delay
        setTimeout(() => {
          deleteKangaruWords()
        }, 500)
      }
    }
  }

  // Delete both "Kangaru" instances from the notes using modular functions
  const deleteKangaruWords = () => {
    console.log('Starting deleteKangaruWords')
    const text = displayedNotesContent || notesContent
    const kangaruPositions = getKangaruPositions()
    
    if (kangaruPositions.length === 0) {
      console.warn('No Kangaru positions found for deletion')
      return
    }
    
    // IMMEDIATELY clear the doodle drawing
    console.log('Clearing doodle paths immediately')
    setDoodlePaths([])
    setCurrentPath([])
    setIsDoodling(false)
    
    // Show redesign animation for 3500ms
    console.log('Showing redesign animation')
    setShowRedesignAnimation(true)
    
    // After 3500ms, delete the text and hide animation
    setTimeout(() => {
      console.log('Deleting text after redesign animation')
      // Use modular deleteWordsFromText from doodle.js
      const updatedText = deleteWordsFromText(text, kangaruPositions)
      console.log('Updated text:', updatedText)
      
      // Update notes
      setNotesContent(updatedText)
      setDisplayedNotesContent(updatedText)
      
      // Hide redesign animation
      setShowRedesignAnimation(false)
      
      // Trigger text rearrange animation
      setIsTextRearranging(true)
      console.log('Deleted text and triggered rearrange animation')
      
      // Clear rearrange animation after it completes (1200ms for new duration)
      setTimeout(() => {
        setIsTextRearranging(false)
        console.log('Text rearrange animation complete')
      }, 1200)
    }, 2000)
    
    // Reset doodle state using modular function - do this immediately
    console.log('Resetting doodle tracking')
    setDoodledWords(resetDoodleTracking())
    
    // Remove burst animations after redesign animation completes
    setTimeout(() => {
      console.log('Clearing burst animations')
      setBurstAnimations([])
    }, 3500)
  }

  // Remove a specific doodle path
  const removeDoodle = (doodleId) => {
    setDoodlePaths(prev => prev.filter(path => path.id !== doodleId))
  }

  // Handle doodle drawing (only when doodle mode is selected)
  const handleMouseDown = (e) => {
    // Only handle doodle if explicitly in doodle mode
    if (!penMode || penTool !== 'doodle') return
    
    e.preventDefault() // Prevent text selection interference
    
    // First tap: start doodling
    if (!isDoodling) {
      const rect = e.currentTarget.getBoundingClientRect()
      setIsDoodling(true)
      setCurrentPath([{
        x: e.clientX - rect.left,
        y: e.clientY - rect.top
      }])
    } else {
      // Second tap: stop doodling
      if (currentPath.length > 1) {
        const doodlePath = emphasizer.createDoodlePath(currentPath, 'doodle')
        setDoodlePaths(prev => [...prev, doodlePath])
        
        // Check if this doodle intersects with any "Kangaru" words
        processDoodleForDeletion(doodlePath)
        
        setCurrentPath([])
      }
      setIsDoodling(false)
    }
  }

  const handleMouseMove = (e) => {
    // Only handle doodle movement if actually doodling
    if (!isDoodling || penTool !== 'doodle') return
    
    e.preventDefault() // Prevent text selection interference
    
    const rect = e.currentTarget.getBoundingClientRect()
    setCurrentPath(prev => [...prev, {
      x: e.clientX - rect.left,
      y: e.clientY - rect.top
    }])
  }

  const handleMouseUp = (e) => {
    // Only handle mouse up for doodle mode
    if (penTool === 'doodle' && isDoodling) {
      e.preventDefault()
      // Doodle ends on second click, not mouse up - handled in handleMouseDown
    }
  }

  // Remove annotation
  const removeAnnotation = (id) => {
    setAnnotations(prev => prev.filter(a => a.id !== id))
  }

  // Typing animation effect
  const typeText = (text, callback, speed = 30) => {
    return new Promise((resolve) => {
      let index = 0;
      const timer = setInterval(() => {
        index++;
        callback(text.substring(0, index));
        if (index >= text.length) {
          clearInterval(timer);
          resolve();
        }
      }, speed);
    });
  }

  // Voice input handlers
  const handleStartVoiceInput = () => {
    if (!voiceInputManager.isSupported()) {
      console.error('Speech Recognition not supported');
      alert('Speech Recognition is not supported in your browser');
      return;
    }

    // Setup callbacks
    voiceInputManager.onTranscript(({ transcript, isFinal }) => {
      setVoiceTranscript(transcript);
      setChatInput(transcript);
      
      if (isFinal) {
        console.log('Voice input finalized:', transcript);
      }
    });

    voiceInputManager.onListeningStart(() => {
      setIsVoiceListening(true);
      setVoiceTranscript('');
    });

    voiceInputManager.onListeningStop((finalTranscript) => {
      setIsVoiceListening(false);
      setVoiceTranscript('');
      console.log('Listening stopped. Final:', finalTranscript);
      
      // Auto-submit if there's transcribed text
      if (finalTranscript && finalTranscript.trim().length > 0) {
        console.log('Auto-submitting voice message:', finalTranscript);
        // Mark that this input is from voice
        setIsCurrentInputVoice(true);
        // Use setTimeout to ensure state updates are processed
        setTimeout(() => {
          // Create and submit a synthetic form event
          const submitEvent = new Event('submit', { bubbles: true, cancelable: true });
          chatInputRef.current?.form?.dispatchEvent(submitEvent);
        }, 100);
      }
    });

    voiceInputManager.onError((error) => {
      console.error('Voice input error:', error);
      setIsVoiceListening(false);
      alert(`Voice input error: ${error}`);
    });

    // Start listening
    voiceInputManager.startListening();
  };

  const handleStopVoiceInput = () => {
    voiceInputManager.stopListening();
    setIsVoiceListening(false);
  };

  useEffect(() => {
    return () => {
      if (progressUnsubscribe.current) progressUnsubscribe.current()
    }
  }, [])

  // (Opening message initialization is now handled in the mount effect above.)

  // Persist key parts of the conversation state for this tab only
  useEffect(() => {
    try {
      if (typeof window !== 'undefined') {
        const payload = {
          chatMessages,
          notesContent,
          displayedNotesContent,
          projectId,
          projectName,
          userName
        }
        window.sessionStorage.setItem(CONVERSATION_STORAGE_KEY, JSON.stringify(payload))
      }
    } catch (err) {
      console.warn('Failed to persist conversation to sessionStorage:', err)
    }
  }, [chatMessages, notesContent, displayedNotesContent, projectId, projectName, userName])

  // Create demo annotations with AI notes - simplified approach
  const createDemoAnnotations = () => {
    // For demo purposes, we'll add annotations manually when user makes them
    // This allows proper text selection and annotation through the normal flow
    // The demo annotations are just for showing the AI note feature
    console.log('Demo annotations can be created by user selecting text and applying tools')
  }

  // Preload final summary when demo is complete
  useEffect(() => {
    if (demoComplete && !notesContent.includes("Overall, I've been weighing")) {
      const summaryNote = `Ok, we've talked about building a solar farm in Turkana. The user emphasized wanting a site that's practical to build and maintain, so I focused on terrain, slope, and access. Lodwar came up first — it's flat, sunny, and has decent road connections, which would also allow energy to reach nearby towns like Kakuma and Kitale, maximizing national impact. We also discussed Lokichar; I noted it's arid with minimal shading and near the oil corridor, so while access may need some improvement, the site could support industrial growth in the future. When we looked north, Lokitaung has great sun but tough basalt terrain, making it a secondary option. The lakeshore near Kalokol looked interesting, but wind, uneven ground, and flooding risk make it less suitable. Katilu and Kangaru plains seem moderately good, with manageable slopes and access to transmission lines, so they could serve as backup or phased expansion zones. Overall, I've been weighing sunlight, soil stability, slope, access, and infrastructure impact. Going forward, let's emphasize Lodwar and Lokichar as primary candidates, consider Katilu/Kangaru as secondary, and deprioritize lakeshore and northern basalt areas when we try to pinpoint the optimal site.`;
      setNotesContent(summaryNote);
      
      // Type out the notes with animation
      typeText(summaryNote, (typed) => {
        setDisplayedNotesContent(typed);
      }, 10);
    }
  }, [demoComplete])

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [chatMessages])

  // Auto-scroll when chat content is being typed
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [displayedChatContent, messageImages])

  const handleChatSubmit = async (e) => {
    e.preventDefault()
    if (!chatInput.trim()) return

    const userMessage = chatInput
    setChatInput('')
    const newMessages = [...chatMessages, { role: 'user', content: userMessage }]
    setChatMessages(newMessages)
    setChatLoading(true)

    try {
      // Add user context to the messages if userName is available
      const messagesWithContext = userName 
        ? [
            { role: 'system', content: `The user's name is ${userName.split(' ')[0]}. Address them by their first name in a friendly manner.` },
            ...newMessages
          ]
        : newMessages;

      const response = await chatWithLandEngineer(messagesWithContext, () => {}, (dataUpdate) => {
        // Append any extracted data/notes to the single card
        console.log('DATA UPDATE RECEIVED:', dataUpdate);
        if (dataUpdate) {
          let extractedText = '';
          
          // Extract notes only - no category labels
          if (dataUpdate.notes) {
            for (const category in dataUpdate.notes) {
              if (dataUpdate.notes[category] && Array.isArray(dataUpdate.notes[category])) {
                dataUpdate.notes[category].forEach(note => {
                  extractedText += `${note} `;
                });
              }
            }
          }
          
          // Append to existing notes
          console.log('EXTRACTED TEXT:', extractedText);
          if (extractedText.trim()) {
            setNotesContent(prev => {
              const updated = prev + extractedText;
              console.log('UPDATED NOTES CONTENT:', updated);
              return updated;
            });
          }
        }
      })
      // Only add message if response is not empty
      if (response && response.content && response.content.trim()) {
        // Add assistant message to chat
        const assistantMessage = { role: 'assistant', content: response.content };
        const newChatMessages = [...newMessages, assistantMessage];
        setChatMessages(newChatMessages);
        const msgIndex = newMessages.length;
        
        // Start typing animation for the response
        setDisplayedChatContent(prev => ({ ...prev, [msgIndex]: '' }));
        
        let typingComplete = false;
        let voiceComplete = false;
        
        // Typing animation - now returns a promise
        typeText(response.content, (typed) => {
          setDisplayedChatContent(prev => ({ ...prev, [msgIndex]: typed }));
        }, 15).then(() => {
          console.log('Typing animation complete');
          typingComplete = true;
          checkAndShowImages();
        });
        
        // Only play voice response if the user input came from voice mode
        if (isCurrentInputVoice) {
          try {
            console.log('Playing voice response for LLM message...');
            await playVoiceResponse(response.content, 'calmFemale').then(() => {
              console.log('Voice narration complete');
              voiceComplete = true;
              checkAndShowImages();
              // Reset voice input flag after processing
              setIsCurrentInputVoice(false);
            }).catch((voiceError) => {
              console.warn('Voice response playback failed (this is non-critical):', voiceError.message);
              voiceComplete = true;
              checkAndShowImages();
              setIsCurrentInputVoice(false);
            });
          } catch (voiceError) {
            console.warn('Voice response playback failed (this is non-critical):', voiceError.message);
            voiceComplete = true;
            checkAndShowImages();
            setIsCurrentInputVoice(false);
          }
        } else {
          // If not voice input, mark voice as complete immediately
          // Typing promise will handle showing images when it completes
          voiceComplete = true;
          console.log('Text input mode - no voice narration');
        }
        
        // Function to show images only when both typing and voice are complete
        const checkAndShowImages = () => {
          if (typingComplete && voiceComplete && response.images && response.images.length > 0) {
            console.log('Both typing and voice complete, showing images...', response.images);
            
            // Show placeholder loading cards immediately with image names
            setMessageImages(prev => ({ ...prev, [msgIndex]: response.images }));
            
            // Initialize all as loading (true means show loading gif)
            const loadingStates = {};
            response.images.forEach((img, idx) => {
              loadingStates[`${msgIndex}-${idx}`] = true;
            });
            setImagesLoadingStates(prev => ({ ...prev, ...loadingStates }));
            
            // After 2.5 seconds, mark images as ready to show (triggers actual image src)
            setTimeout(() => {
              console.log('Marking images as ready to show');
              setImagesReadyToShow(prev => ({ ...prev, [msgIndex]: true }));
            }, 2650);
          } else {
            console.log(`Not ready for images yet - typing: ${typingComplete}, voice: ${voiceComplete}, has images: ${response.images && response.images.length > 0}`);
          }
        }
        
        // Trigger notes loading after response appears
        setNotesLoading(true);
        
        // Check if this is the final demo message
        if (response.content.includes("I think I have sufficient information")) {
          // Wait 4000ms before loading final notes
          setTimeout(() => {
            setDemoComplete(true);
            setNotesLoading(false);
          }, 4000);
        }
      }
    } catch (error) {
      console.error('Chat error:', error)
      setChatMessages([...newMessages, { role: 'assistant', content: 'Sorry, I encountered an error. Please try again.' }])
    } finally {
      setChatLoading(false)
    }
  }

  const handleChatKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleChatSubmit(e)
    }
  }

  return (
    <div
      style={{
        background: '#fff',
        minHeight: '100vh',
        width: '100%',
        position: 'relative',
        display: 'flex'
      }}
      onClick={() => menuOpen && setMenuOpen(false)}
    >
      {/* White space on left */}
      <div style={{
        width: '65%',
        background: '#fff',
        height: '100vh',
        display: 'flex',
        flexDirection: 'column',
        padding: '2rem',
        boxSizing: 'border-box'
      }}>
        {/* Create Project Modal */}
        {showCreateProject && (
          <div style={{
            position: 'fixed',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            background: 'rgba(0, 0, 0, 0.5)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 2000
          }}
          onClick={() => setShowCreateProject(false)}
          >
            <div style={{
              background: '#fff',
              borderRadius: '24px',
              padding: '2rem',
              width: '90%',
              maxWidth: '500px',
              boxShadow: '0 8px 32px rgba(0, 0, 0, 0.2)'
            }}
            onClick={(e) => e.stopPropagation()}
            >
              <div style={{
                display: 'flex',
                alignItems: 'center',
                gap: '0.75rem',
                marginBottom: '0.5rem'
              }}>
                <img src={createProjectIcon} alt="Create" style={{ width: '28px', height: '28px' }} />
                <h2 style={{
                  margin: 0,
                  fontFamily: 'Gabarito, sans-serif',
                  fontSize: '1.4rem',
                  color: '#1b5e20'
                }}>
                  Create Project
                </h2>
              </div>
              <p style={{
                margin: '0 0 1.5rem 0',
                fontFamily: 'Gabarito, sans-serif',
                fontSize: '0.85rem',
                color: '#666'
              }}>
                Give your Infrastructure Project a name
              </p>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                <div>
                  <label style={{
                    display: 'block',
                    marginBottom: '0.5rem',
                    fontFamily: 'Gabarito, sans-serif',
                    fontSize: '0.85rem',
                    fontWeight: 600,
                    color: '#333'
                  }}>
                    Project Name *
                  </label>
                  <input
                    type="text"
                    value={projectName}
                    onChange={(e) => setProjectName(e.target.value)}
                    placeholder="e.g., Nairobi Solar Farm"
                    style={{
                      width: '100%',
                      padding: '0.75rem',
                      borderRadius: '12px',
                      border: '1px solid #ddd',
                      fontFamily: 'Gabarito, sans-serif',
                      fontSize: '0.9rem',
                      outline: 'none',
                      boxSizing: 'border-box',
                      transition: 'border 0.2s'
                    }}
                    onFocus={(e) => e.target.style.border = '1px solid #1b5e20'}
                    onBlur={(e) => e.target.style.border = '1px solid #ddd'}
                  />
                </div>

                <div>
                  <label style={{
                    display: 'block',
                    marginBottom: '0.5rem',
                    fontFamily: 'Gabarito, sans-serif',
                    fontSize: '0.85rem',
                    fontWeight: 600,
                    color: '#333'
                  }}>
                    Project ID
                  </label>
                  <input
                    type="text"
                    value={projectId}
                    onChange={(e) => setProjectId(e.target.value)}
                    style={{
                      width: '100%',
                      padding: '0.75rem',
                      borderRadius: '12px',
                      border: '1px solid #ddd',
                      fontFamily: 'Gabarito, sans-serif',
                      fontSize: '0.9rem',
                      outline: 'none',
                      boxSizing: 'border-box',
                      background: '#f9f9f9',
                      transition: 'border 0.2s'
                    }}
                    onFocus={(e) => e.target.style.border = '1px solid #1b5e20'}
                    onBlur={(e) => e.target.style.border = '1px solid #ddd'}
                  />
                </div>

                <div>
                  <label style={{
                    display: 'block',
                    marginBottom: '0.5rem',
                    fontFamily: 'Gabarito, sans-serif',
                    fontSize: '0.85rem',
                    fontWeight: 600,
                    color: '#333'
                  }}>
                    Your Name *
                  </label>
                  <input
                    type="text"
                    value={userName}
                    onChange={(e) => setUserName(e.target.value)}
                    placeholder="e.g., John Doe"
                    style={{
                      width: '100%',
                      padding: '0.75rem',
                      borderRadius: '12px',
                      border: '1px solid #ddd',
                      fontFamily: 'Gabarito, sans-serif',
                      fontSize: '0.9rem',
                      outline: 'none',
                      boxSizing: 'border-box',
                      transition: 'border 0.2s'
                    }}
                    onFocus={(e) => e.target.style.border = '1px solid #1b5e20'}
                    onBlur={(e) => e.target.style.border = '1px solid #ddd'}
                  />
                </div>
              </div>

              <div style={{
                display: 'flex',
                gap: '0.75rem',
                marginTop: '1.5rem',
                justifyContent: 'flex-end'
              }}>
                <button
                  onClick={() => setShowCreateProject(false)}
                  style={{
                    padding: '0.75rem 1.5rem',
                    borderRadius: '12px',
                    border: '1px solid #ddd',
                    background: '#fff',
                    color: '#666',
                    cursor: 'pointer',
                    fontFamily: 'Gabarito, sans-serif',
                    fontSize: '0.9rem',
                    fontWeight: 600,
                    transition: 'all 0.2s'
                  }}
                  onMouseEnter={(e) => e.target.style.background = '#f5f5f5'}
                  onMouseLeave={(e) => e.target.style.background = '#fff'}
                >
                  Cancel
                </button>
                <button
                  onClick={() => {
                    if (projectName && userName) {
                      // Reset project-related state for new project
                      setChatMessages([{
                        role: 'assistant',
                        content: "What do you wanna build?"
                      }]);
                      setNotesContent('');
                      setDemoComplete(false);
                      setAnnotations([]);
                      setDoodlePaths([]);
                      setChatInput('');
                      setShowCreateProject(false);
                    }
                  }}
                  disabled={!projectName || !userName}
                  style={{
                    padding: '0.75rem 1.5rem',
                    borderRadius: '12px',
                    border: 'none',
                    background: projectName && userName ? '#1b5e20' : '#ccc',
                    color: '#fff',
                    cursor: projectName && userName ? 'pointer' : 'not-allowed',
                    fontFamily: 'Gabarito, sans-serif',
                    fontSize: '0.9rem',
                    fontWeight: 600,
                    transition: 'all 0.2s'
                  }}
                  onMouseEnter={(e) => projectName && userName && (e.target.style.background = '#0d3617')}
                  onMouseLeave={(e) => projectName && userName && (e.target.style.background = '#1b5e20')}
                >
                  Create Project
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Chat Interface */}
        <div style={{
          flex: 1,
          display: 'flex',
          flexDirection: 'column',
          height: '100%'
        }}>
          {/* Chat Header */}
          <div style={{
            marginBottom: '1rem',
            borderBottom: '1px solid #eee',
            paddingBottom: '1rem'
          }}>
            <h2 style={{ margin: 0, fontSize: '1.2rem', color: '#1b5e20', fontFamily: 'Gabarito, sans-serif' }}>
              🏗️ Your Personal Land Engineer
            </h2>
            <p style={{ margin: '0.3rem 0 0 0', fontSize: '0.8rem', color: '#999' }}>AI-powered insights for your project</p>
            
            {/* Create Project Button */}
            <button
              onClick={() => setShowCreateProject(true)}
              style={{
                marginTop: '1rem',
                background: '#1b5e20',
                color: '#fff',
                border: 'none',
                borderRadius: '20px',
                padding: '0.75rem 1.2rem',
                cursor: 'pointer',
                fontFamily: 'Gabarito, sans-serif',
                fontSize: '0.8rem',
                fontWeight: 600,
                display: 'flex',
                alignItems: 'center',
                gap: '0.75rem',
                boxShadow: '0 2px 8px rgba(0, 0, 0, 0.15)',
                transition: 'all 0.2s ease'
              }}
              onMouseEnter={(e) => {
                e.target.style.boxShadow = '0 4px 12px rgba(0, 0, 0, 0.25)';
                e.target.style.transform = 'translateY(-1px)';
              }}
              onMouseLeave={(e) => {
                e.target.style.boxShadow = '0 2px 8px rgba(0, 0, 0, 0.15)';
                e.target.style.transform = 'translateY(0)';
              }}
            >
              <img src={createProjectIcon} alt="Create" style={{ width: '18px', height: '18px', flexShrink: 0 }} />
              <div style={{ textAlign: 'left' }}>
                <div style={{ fontWeight: 700, marginBottom: '0.2rem' }}>Create Project</div>
                <div style={{ fontSize: '0.65rem', fontWeight: 400, opacity: 0.9 }}>
                  Tell Terra AI about Your Infrastructure Project
                </div>
              </div>
            </button>
          </div>

          {/* Chat Messages */}
          <div style={{
            flex: 1,
            overflowY: 'auto',
            marginBottom: '1rem',
            display: 'flex',
            flexDirection: 'column',
            gap: '0.75rem',
            scrollBehavior: 'smooth',
            paddingRight: '0.5rem'
          }}>
            {chatMessages.length === 0 && (
              <div style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                height: '100%',
                color: '#ccc',
                fontFamily: 'Gabarito, sans-serif',
                fontSize: '0.9rem',
                textAlign: 'center'
              }}>
                Start a conversation with the Land Engineer about your project
              </div>
            )}
            {chatMessages.map((msg, idx) => (
              <div key={idx}>
                <div 
                  style={{
                    display: 'flex',
                    justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start',
                    gap: '0.5rem'
                  }}
                >
                  <div style={{
                    maxWidth: '80%',
                    padding: '0.75rem 1rem',
                    borderRadius: '8px',
                    background: msg.role === 'user' ? '#E8DCC4' : '#fff',
                    border: msg.role === 'user' ? 'none' : '1px solid #eee',
                    color: '#333',
                    fontFamily: 'Gabarito, sans-serif',
                    fontSize: '1.05rem',
                    lineHeight: '1.4',
                    wordWrap: 'break-word'
                  }}>
                    {msg.role === 'assistant' && idx === 0 ? (
                      <span>
                        {openingMessageTyped}
                        <span
                          style={{
                            display: 'inline-block',
                            marginLeft: '0.1rem',
                            animation: 'blink 1s steps(1) infinite',
                            fontWeight: 'bold'
                          }}
                        >
                          |
                        </span>
                      </span>
                    ) : msg.role === 'assistant' && displayedChatContent[idx] !== undefined
                      ? displayedChatContent[idx]
                      : msg.content}
                  </div>
                </div>
                
                {msg.role === 'assistant' && messageImages[idx] && messageImages[idx].length > 0 && (
                  <div style={{
                    display: 'flex',
                    justifyContent: 'flex-start',
                    gap: '0.75rem',
                    marginTop: '0.8rem',
                    flexWrap: 'wrap',
                    maxWidth: '70%',
                    animation: 'fadeIn 0.6s ease-in'
                  }}>
                    {messageImages[idx].map((imageName, imgIdx) => {
                      // Only get imageSrc if images are ready to show (after delay)
                      const shouldShowImage = imagesReadyToShow[idx];
                      const imageSrc = shouldShowImage && imageName ? imageMap[imageName] : null;
                      const loadingKey = `${idx}-${imgIdx}`;
                      const isLoading = imagesLoadingStates[loadingKey] === true;
                      
                      return (
                        <div
                          key={imgIdx}
                          style={{
                            display: 'flex',
                            flexDirection: 'column',
                            borderRadius: '16px',
                            overflow: 'hidden',
                            background: '#fff',
                            boxShadow: '0 4px 12px rgba(0,0,0,0.1)',
                            transition: 'all 0.3s ease',
                            cursor: imageName ? 'pointer' : 'default',
                            flex: '0 1 calc(45% - 0.5rem)',
                            minWidth: '160px',
                            position: 'relative',
                            height: '140px'
                          }}
                          onMouseOver={(e) => {
                            if (imageName && !isLoading) {
                              e.currentTarget.style.boxShadow = '0 12px 32px rgba(0,0,0,0.18)';
                              e.currentTarget.style.transform = 'translateY(-4px)';
                            }
                          }}
                          onMouseOut={(e) => {
                            if (imageName && !isLoading) {
                              e.currentTarget.style.boxShadow = '0 8px 24px rgba(0,0,0,0.12)';
                              e.currentTarget.style.transform = 'translateY(0)';
                            }
                          }}
                        >
                          {/* Show placeholder loading card */}
                          {isLoading && (
                            <div style={{
                              width: '100%',
                              height: '140px',
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'center',
                              background: '#f5f5f5',
                              borderRadius: '16px',
                              animation: 'fadeIn 0.4s ease-in'
                            }}>
                              <img 
                                src={imageLoadingGif}
                                alt="Loading"
                                style={{
                                  width: '50px',
                                  height: '50px',
                                  objectFit: 'contain',
                                  filter: 'drop-shadow(0 2px 4px rgba(0,0,0,0.1))'
                                }}
                              />
                            </div>
                          )}
                          {/* Show actual image with fade-in */}
                          {imageSrc && (
                            <img 
                              src={imageSrc}
                              alt={imageName}
                              style={{
                                width: '100%',
                                height: '140px',
                                objectFit: 'cover',
                                borderRadius: '16px',
                                opacity: isLoading ? 0 : 1,
                                transition: 'opacity 0.5s ease-in-out'
                              }}
                              onLoad={() => {
                                console.log('Image loaded:', imageName);
                                setImagesLoadingStates(prev => ({
                                  ...prev,
                                  [loadingKey]: false
                                }));
                              }}
                              onError={() => {
                                console.warn('Image failed to load:', imageName);
                                setImagesLoadingStates(prev => ({
                                  ...prev,
                                  [loadingKey]: false
                                }));
                              }}
                            />
                          )}
                          {/* Show label only when loaded */}
                          {imageSrc && !isLoading && (
                            <div style={{
                              padding: '1rem',
                              textAlign: 'center',
                              fontFamily: 'Gabarito, sans-serif',
                              fontSize: '0.9rem',
                              color: '#555',
                              fontWeight: 500,
                              wordWrap: 'break-word'
                            }}>
                              {imageName.replace(/[_-]/g, ' ').replace(/\.(jpg|jpeg|png)$/i, '')}
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            ))}
            {isVoiceListening && (
              <div style={{
                display: 'flex',
                justifyContent: 'flex-end',
                gap: '0.5rem',
                alignItems: 'flex-end'
              }}>
                <div style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '0.5rem',
                  maxWidth: '80%',
                  padding: '0.75rem 1rem',
                  borderRadius: '8px',
                  background: '#E8DCC4',
                  minHeight: '40px'
                }}>
                  <img 
                    src={listeningGif} 
                    alt="Listening" 
                    style={{ 
                      width: '24px', 
                      height: '24px',
                      objectFit: 'contain'
                    }} 
                  />
                  <span style={{
                    fontFamily: 'Gabarito, sans-serif',
                    fontSize: '0.9rem',
                    color: '#666',
                    fontStyle: 'italic'
                  }}>
                    {voiceTranscript || 'Listening...'}
                  </span>
                </div>
              </div>
            )}
            {chatLoading && (
              <div style={{
                display: 'flex',
                justifyContent: 'flex-start',
                gap: '0.5rem',
                alignItems: 'flex-start'
              }}>
                <div style={{
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '0.5rem',
                  maxWidth: '80%'
                }}>
                  <div style={{
                    padding: '0.75rem 1rem',
                    borderRadius: '8px',
                    background: '#fff',
                    border: '1px solid #eee',
                    color: '#666',
                    fontFamily: 'Gabarito, sans-serif',
                    fontSize: '0.85rem',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '0.5rem'
                  }}>
                    <div style={{
                      width: '16px',
                      height: '16px',
                      border: '2px solid #1b5e20',
                      borderTop: '2px solid transparent',
                      borderRadius: '50%',
                      animation: 'spin 0.8s linear infinite',
                      flexShrink: 0
                    }} />
                    <span>Analyzing your response...</span>
                  </div>
                </div>
              </div>
            )}
            <div ref={chatEndRef} />
          </div>

          {/* Chat Input */}
          <form onSubmit={handleChatSubmit} style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
            <div style={{
              flex: 1,
              display: 'flex',
              gap: '0.5rem',
              alignItems: 'center',
              background: isVoiceListening ? '#e8f5e9' : '#f9f9f9',
              borderRadius: '100px',
              padding: '0.5rem 1rem',
              border: isVoiceListening ? '2px solid #1b5e20' : '1px solid #e0e0e0',
              transition: 'all 0.2s'
            }}>
              <input
                ref={chatInputRef}
                type="text"
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                onKeyDown={handleChatKeyDown}
                placeholder={isVoiceListening ? "Listening... speak now" : "Ask about your project..."}
                disabled={chatLoading}
                style={{
                  flex: 1,
                  border: 'none',
                  background: 'transparent',
                  fontFamily: 'Gabarito, sans-serif',
                  fontSize: '0.9rem',
                  outline: 'none',
                  boxSizing: 'border-box',
                  caretColor: '#1b5e20',
                  caretWidth: '2px'
                }}
              />
              <button
                type="button"
                onClick={isVoiceListening ? handleStopVoiceInput : handleStartVoiceInput}
                onMouseEnter={(e) => {
                  e.target.style.opacity = '1';
                  setHoveredTool('voice');
                }}
                onMouseLeave={(e) => {
                  e.target.style.opacity = isVoiceListening ? '1' : '0.6';
                  setHoveredTool(null);
                }}
                style={{
                  background: isVoiceListening ? 'rgba(27, 94, 32, 0.2)' : 'none',
                  border: isVoiceListening ? '1px solid #1b5e20' : 'none',
                  borderRadius: isVoiceListening ? '50%' : '0',
                  cursor: 'pointer',
                  padding: '0.25rem',
                  display: 'flex',
                  alignItems: 'center',
                  opacity: isVoiceListening ? '1' : '0.6',
                  transition: 'all 0.2s',
                  position: 'relative',
                  width: isVoiceListening ? '28px' : 'auto',
                  height: isVoiceListening ? '28px' : 'auto',
                  justifyContent: 'center'
                }}
              >
                <img src={voiceModeIcon} alt="Voice" style={{ width: '20px', height: '20px', filter: isVoiceListening ? 'brightness(0.7)' : 'none' }} />
                {hoveredTool === 'voice' && (
                  <div className="custom-tooltip" style={{
                    bottom: '35px',
                    right: '0'
                  }}>
                    {isVoiceListening ? 'Stop listening (click again or speak)' : 'Click to speak to the AI'}
                  </div>
                )}
              </button>
            </div>
            <button
              type="submit"
              disabled={chatLoading || !chatInput.trim()}
              onMouseEnter={(e) => {
                if (!chatLoading) {
                  e.target.style.background = '#0d3617';
                  setHoveredTool('send');
                }
              }}
              onMouseLeave={(e) => {
                if (!chatLoading) {
                  e.target.style.background = '#1b5e20';
                  setHoveredTool(null);
                }
              }}
              style={{
                background: '#1b5e20',
                color: '#fff',
                border: 'none',
                borderRadius: '50px',
                width: '40px',
                height: '40px',
                cursor: chatLoading ? 'not-allowed' : 'pointer',
                fontFamily: 'Gabarito, sans-serif',
                fontWeight: 600,
                opacity: chatLoading ? 0.6 : 1,
                transition: 'all 0.2s',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                padding: 0,
                position: 'relative'
              }}
            >
              <img src={sendIcon} alt="Send" style={{ width: '20px', height: '20px', filter: 'brightness(0) invert(1)' }} />
              {hoveredTool === 'send' && !chatLoading && chatInput.trim() && (
                <div className="custom-tooltip" style={{
                  bottom: '50px',
                  right: '0'
                }}>
                  Send message to AI assistant
                </div>
              )}
            </button>
          </form>
        </div>
      </div>
      
      {/* Green section on right - 35% */}
      <div style={{
        width: '35%',
        background: mode === 'engineering-board' ? '#ffffff' : '#1b5e20',
        height: '100vh',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'flex-end',
        justifyContent: 'flex-start',
        padding: '2rem',
        position: 'relative',
        transition: 'background 0.3s ease',
        overflowY: 'auto'
      }}>
        {/* Menu icon on top right */}
        <div style={{ position: 'absolute', right: '1rem', top: '1rem', zIndex: 1001 }}>
          <img 
            src={menuIcon} 
            alt="Menu" 
            onClick={() => setMenuOpen(!menuOpen)}
            style={{
              width: '24px',
              height: '24px',
              cursor: 'pointer',
              filter: mode === 'engineering-board' ? 'brightness(0)' : 'none',
              opacity: 0.7
            }} 
          />
          
          {/* Dropdown Menu */}
          {menuOpen && (
            <div style={{
              position: 'absolute',
              right: '0',
              top: '2rem',
              background: mode === 'engineering-board' ? '#f5f5f5' : '#fff',
              border: `1px solid ${mode === 'engineering-board' ? '#ddd' : '#ccc'}`,
              borderRadius: '8px',
              boxShadow: '0 4px 12px rgba(0,0,0,0.15)',
              zIndex: 2000,
              minWidth: '200px',
              overflow: 'hidden'
            }}>
              <div 
                onClick={() => {
                  setMode('project-cards')
                  setMenuOpen(false)
                }}
                style={{
                  padding: '1rem',
                  cursor: 'pointer',
                  background: mode === 'project-cards' ? '#e8f5e9' : 'transparent',
                  color: '#000',
                  fontFamily: 'Gabarito, sans-serif',
                  borderBottom: '1px solid #eee',
                  transition: 'background 0.2s',
                  display: 'flex',
                  gap: '0.75rem',
                  alignItems: 'flex-start'
                }}
                onMouseEnter={(e) => e.target.style.background = mode === 'project-cards' ? '#e8f5e9' : '#f9f9f9'}
                onMouseLeave={(e) => e.target.style.background = mode === 'project-cards' ? '#e8f5e9' : 'transparent'}
              >
                <img src={aiIcon} alt="AI" style={{ width: '20px', height: '20px', flexShrink: 0 }} />
                <div>
                  <div style={{ fontWeight: 600, marginBottom: '0.3rem' }}>Project Cards</div>
                  <div style={{ fontSize: '0.7rem', color: '#666', lineHeight: '1.3' }}>Get your Project Summary by AI</div>
                </div>
              </div>
              <div 
                onClick={() => {
                  setMode('engineering-board')
                  setMenuOpen(false)
                }}
                style={{
                  padding: '1rem',
                  cursor: 'pointer',
                  background: mode === 'engineering-board' ? '#e8f5e9' : 'transparent',
                  color: '#000',
                  fontFamily: 'Gabarito, sans-serif',
                  transition: 'background 0.2s',
                  display: 'flex',
                  gap: '0.75rem',
                  alignItems: 'flex-start'
                }}
                onMouseEnter={(e) => e.target.style.background = mode === 'engineering-board' ? '#e8f5e9' : '#f9f9f9'}
                onMouseLeave={(e) => e.target.style.background = mode === 'engineering-board' ? '#e8f5e9' : 'transparent'}
              >
                <img src={whiteboardIcon} alt="Whiteboard" style={{ width: '20px', height: '20px', flexShrink: 0 }} />
                <div>
                  <div style={{ fontWeight: 600, marginBottom: '0.3rem' }}>Engineering Board</div>
                  <div style={{ fontSize: '0.7rem', color: '#666', lineHeight: '1.3' }}>See how Land Engineer thinks about your project</div>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Content based on mode */}
        {mode === 'project-cards' && (
          <>
            {/* Single Notes Card */}
            <div style={{
              width: '100%',
              maxWidth: '95%',
              margin: '3rem auto 0 auto',
              background: '#ffffff',
              borderRadius: '16px',
              padding: '2rem',
              minHeight: 'calc(100vh - 250px)',
              maxHeight: 'calc(100vh - 250px)',
              overflowY: 'auto',
              boxShadow: '0 4px 12px rgba(0, 0, 0, 0.12)',
              position: 'relative'
            }}>
              <h3 style={{
                margin: '0 0 1.5rem 0',
                fontSize: '1.1rem',
                fontWeight: 700,
                fontFamily: 'Gabarito, sans-serif',
                color: '#8B6F47',
                textTransform: 'uppercase',
                letterSpacing: '0.5px'
              }}>
                📝 Project Notes
              </h3>
              
              <div 
                ref={notesTextRef}
                onMouseUp={handleTextSelect}
                onMouseDown={handleMouseDown}
                onMouseMove={handleMouseMove}
                style={{
                  fontFamily: 'Gabarito, sans-serif',
                  fontSize: '0.9rem',
                  lineHeight: '1.8',
                  color: '#333',
                  whiteSpace: 'pre-wrap',
                  wordWrap: 'break-word',
                  position: 'relative',
                  userSelect: 'text',
                  WebkitUserSelect: 'text',
                  WebkitTouchCallout: 'none',
                  cursor: penMode ? (
                    penTool === 'doodle' ? 'crosshair' : 'text'
                  ) : 'default',
                  minHeight: '200px',
                  display: 'block',
                  overflow: 'visible',
                  animation: isTextRearranging ? 'textRearrange 1.2s cubic-bezier(0.34, 1.56, 0.64, 1)' : 'none'
                }}
              >
                {notesLoading && !displayedNotesContent ? (
                  <div style={{
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: '1rem',
                    textAlign: 'center',
                    width: '100%',
                    height: '100%'
                  }}>
                    <img src={noteLoadingGif} alt="Loading" style={{ width: '40px', height: '40px' }} />
                    <span style={{ color: '#8B6F47', fontWeight: 600, fontSize: '0.9rem' }}>Synthesizing information so far...</span>
                  </div>
                ) : (
                  <>
                    {displayedNotesContent || notesContent || <span style={{ color: 'rgba(0,0,0,0.3)', fontStyle: 'italic' }}>AI will extract and write notes here as you chat...</span>}
                    {(displayedNotesContent || notesContent) && <span className="data-card-cursor">|</span>}
                  </>
                )}
                
                {/* Render text annotations */}
                {annotations && annotations.filter(ann => {
                  const isValid = emphasizer.isValidAnnotation(ann)
                  return isValid
                }).map(annotation => {
                  const aiNote = aiNotes[annotation.id]
                  return [
                    // Annotation highlight/underline/circle
                    <div
                      key={`ann-${annotation.id}`}
                      onClick={() => removeAnnotation(annotation.id)}
                      style={{
                        ...emphasizer.getAnnotationStyle(annotation),
                        opacity: 0.85,
                        pointerEvents: 'auto',
                        zIndex: 10
                      }}
                      onMouseEnter={(e) => {
                        e.currentTarget.style.opacity = '1'
                        e.currentTarget.style.boxShadow = '0 0 8px rgba(0,0,0,0.2)'
                      }}
                      onMouseLeave={(e) => {
                        e.currentTarget.style.opacity = '0.85'
                        e.currentTarget.style.boxShadow = 'none'
                      }}
                      title="Click to remove annotation"
                    />,
                    
                    // AI Icon - tiny ai_icon next to annotation
                    aiNote && (
                      <div
                        key={`icon-${annotation.id}`}
                        style={{
                          position: 'absolute',
                          right: `-20px`,
                          top: `${annotation.top + annotation.height / 2 - 8}px`,
                          width: '16px',
                          height: '16px',
                          cursor: 'pointer',
                          zIndex: 11,
                          transition: 'all 0.2s ease'
                        }}
                        onMouseEnter={() => setHoveredAnnotationId(annotation.id)}
                        onMouseLeave={() => setHoveredAnnotationId(null)}
                      >
                        <img 
                          src={aiIcon} 
                          alt="AI Note" 
                          style={{
                            width: '100%',
                            height: '100%',
                            borderRadius: '50%',
                            opacity: hoveredAnnotationId === annotation.id ? 1 : 0.6,
                            filter: 'drop-shadow(0 2px 4px rgba(0,0,0,0.2))',
                            transition: 'all 0.2s ease'
                          }}
                        />
                      </div>
                    ),
                    
                    // AI Note Popup - appears on hover
                    hoveredAnnotationId === annotation.id && aiNote && (
                      <div
                        key={`popup-${annotation.id}`}
                        style={{
                          position: 'absolute',
                          bottom: `${annotation.top + annotation.height + 10}px`,
                          right: '0px',
                          background: '#ffffff',
                          border: '1px solid #e0e0e0',
                          borderRadius: '12px',
                          padding: '12px 16px',
                          maxWidth: '300px',
                          boxShadow: '0 8px 24px rgba(0,0,0,0.15)',
                          zIndex: 1000,
                          animation: 'popupFadeIn 0.2s ease',
                          fontFamily: 'Gabarito, sans-serif',
                          fontSize: '0.8rem',
                          lineHeight: '1.5',
                          color: '#333',
                          pointerEvents: 'auto'
                        }}
                      >
                        <div style={{
                          fontWeight: 700,
                          marginBottom: '6px',
                          color: '#1b5e20',
                          fontSize: '0.85rem'
                        }}>
                          💡 {aiNote.insight}
                        </div>
                        <div style={{
                          color: '#555',
                          fontSize: '0.75rem',
                          lineHeight: '1.4'
                        }}>
                          {aiNote.note}
                        </div>
                        {/* Popup arrow */}
                        <div
                          style={{
                            position: 'absolute',
                            bottom: '-6px',
                            right: '20px',
                            width: '0',
                            height: '0',
                            borderLeft: '6px solid transparent',
                            borderRight: '6px solid transparent',
                            borderTop: '6px solid #ffffff',
                            filter: 'drop-shadow(0 2px 2px rgba(0,0,0,0.1))'
                          }}
                        />
                      </div>
                    )
                  ].filter(Boolean)
                }).flat()}
                
                {/* Render doodle paths */}
                <svg
                  style={{
                    position: 'absolute',
                    top: 0,
                    left: 0,
                    width: '100%',
                    height: '100%',
                    pointerEvents: penTool === 'doodle' ? 'auto' : 'none',
                    zIndex: 5
                  }}
                >
                  {!notesLoading && doodlePaths.filter(path => emphasizer.isValidDoodlePath(path)).map(path => {
                    const pathData = emphasizer.generatePathData(path.points, path.type)
                    return (
                    <path
                      key={path.id}
                      d={pathData}
                      stroke={path.color}
                      strokeWidth="2"
                      fill="none"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      style={{ cursor: 'pointer', pointerEvents: 'auto' }}
                      onClick={() => removeDoodle(path.id)}
                    />
                    )
                  })}
                  
                  {/* Current path being drawn */}
                  {!notesLoading && currentPath.length > 1 && (
                    <path
                      d={`M ${currentPath.map(p => `${p.x},${p.y}`).join(' L ')}`}
                      stroke="#9B59B6"
                      strokeWidth="2"
                      fill="none"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    />
                  )}
                </svg>
                
                {/* Render text burst animations */}
                {burstAnimations.map(burst => (
                  <div
                    key={burst.id}
                    style={{
                      position: 'absolute',
                      top: `${burst.top}px`,
                      left: `${burst.left}px`,
                      transform: 'translate(-50%, -50%)',
                      zIndex: 20,
                      animation: 'burstFade 1.5s ease-out forwards'
                    }}
                  >
                    <img 
                      src={textBurstGif} 
                      alt="Burst" 
                      style={{
                        width: '140px',
                        height: '140px',
                        pointerEvents: 'none'
                      }}
                    />
                  </div>
                ))}
                
                {/* Render redesign animation overlay */}
                {showRedesignAnimation && (
                  <div
                    style={{
                      position: 'absolute',
                      top: '50%',
                      left: '50%',
                      transform: 'translate(-50%, -50%)',
                      zIndex: 25,
                      width: '100%',
                      height: '100%',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center'
                    }}
                  >
                    <img 
                      src={textRedesignGif} 
                      alt="Redesign" 
                      style={{
                        width: '80px',
                        height: '80px',
                        objectFit: 'contain',
                        pointerEvents: 'none'
                      }}
                    />
                  </div>
                )}
              </div>

              {/* Pen Icon */}
              <button
                onClick={() => setPenMode(!penMode)}
                onMouseEnter={(e) => {
                  e.target.style.boxShadow = '0 4px 12px rgba(0,0,0,0.15)';
                  setHoveredTool('pen');
                }}
                onMouseLeave={(e) => {
                  e.target.style.boxShadow = '0 2px 8px rgba(0,0,0,0.1)';
                  setHoveredTool(null);
                }}
                style={{
                  position: 'absolute',
                  bottom: '0.8rem',
                  right: '0.8rem',
                  background: 'rgba(255,255,255,0.8)',
                  border: 'none',
                  borderRadius: '50%',
                  width: '28px',
                  height: '28px',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  transition: 'all 0.2s ease',
                  boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
                  opacity: penMode ? 1 : 0.6
                }}
              >
                <img src={penIcon} alt="Pen" style={{ width: '16px', height: '16px' }} />
                {hoveredTool === 'pen' && (
                  <div className="custom-tooltip" style={{
                    bottom: '40px',
                    right: '0'
                  }}>
                    Use these tools to emphasize features you want for your project
                  </div>
                )}
              </button>

              {/* Pen Mode Toolbar */}
              {penMode && (
                <div style={{
                  position: 'absolute',
                  bottom: '3.2rem',
                  right: '0.8rem',
                  background: '#fff',
                  border: '2px solid #000',
                  borderRadius: '16px',
                  boxShadow: '0 4px 16px rgba(0,0,0,0.15)',
                  display: 'flex',
                  gap: '0.5rem',
                  padding: '0.5rem',
                  animation: 'slideUp 0.2s ease',
                  zIndex: 50
                }}>
                  {selectedText && (
                    <div style={{
                      padding: '0.6rem 1rem',
                      borderRadius: '8px',
                      background: '#4A90E2',
                      color: '#ffffff',
                      fontFamily: 'Gabarito, sans-serif',
                      fontSize: '0.75rem',
                      fontWeight: 700,
                      maxWidth: '200px',
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap',
                      border: 'none',
                      boxShadow: '0 2px 8px rgba(74, 144, 226, 0.3)',
                      letterSpacing: '0.5px'
                    }}>
                      ✓ {selectedText}
                    </div>
                  )}
                  {[
                    { tool: 'highlight', label: 'Highlight', color: '#FFFF00', icon: highlightIcon },
                    { tool: 'underline', label: 'Underline', color: '#0000FF', icon: underlineIcon },
                    { tool: 'circle', label: 'Circle', color: '#4ECDC4', icon: circleIcon },
                    { tool: 'doodle', label: 'Doodle', color: '#9B59B6', icon: penIcon }
                  ].map(({ tool, label, color, icon }) => (
                    <button
                      key={tool}
                      onClick={() => {
                        if (tool === 'doodle') {
                          setPenTool(isDoodling ? null : 'doodle')
                        } else if (selectedText) {
                          applyAnnotation(tool)
                        }
                      }}
                      onMouseEnter={() => setHoveredTool(tool)}
                      onMouseLeave={() => setHoveredTool(null)}
                      style={{
                        padding: '0.4rem 0.8rem',
                        borderRadius: '12px',
                        border: `2px solid ${color}`,
                        background: tool === 'doodle' && penTool === 'doodle' ? `${color}40` : (selectedText && tool !== 'doodle' ? `${color}20` : '#fff'),
                        cursor: selectedText || tool === 'doodle' ? 'pointer' : 'not-allowed',
                        fontFamily: 'Gabarito, sans-serif',
                        fontSize: '0.75rem',
                        fontWeight: 600,
                        color: tool === 'doodle' && penTool === 'doodle' ? color : '#333',
                        transition: 'all 0.2s ease',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        position: 'relative',
                        opacity: (selectedText && tool !== 'doodle') || tool === 'doodle' ? 1 : 0.5
                      }}
                    >
                      <img src={icon} alt={tool} style={{ width: '18px', height: '18px' }} />
                      {hoveredTool === tool && (
                        <div className="custom-tooltip" style={{
                          bottom: '45px',
                          left: '50%',
                          transform: 'translateX(-50%)'
                        }}>
                          {tool === 'doodle' 
                            ? (penTool === 'doodle' ? 'Drawing... Tap again to stop' : 'Click to start drawing')
                            : (selectedText ? `Click to ${label.toLowerCase()} selected text` : `Select text first to ${label.toLowerCase()}`)}
                        </div>
                      )}
                    </button>
                  ))}
                </div>
              )}
            </div>

            {/* Find Where To Build Button */}
            {isThinking && latestProgressMessage && (
              <div
                className="analysis-progress-card"
                style={{
                  position: 'absolute',
                  bottom: '5.5rem',
                  right: '2rem',
                  maxWidth: '360px',
                  zIndex: 120
                }}
              >
                <div className="analysis-progress-pill">
                  <span className="analysis-progress-dot" />
                  <span className="analysis-progress-label">Terra AI is analyzing your site…</span>
                </div>
                <div className="analysis-progress-body">
                  <div className="analysis-progress-title">Live assessment</div>
                  <div className="analysis-progress-text">
                    {latestProgressMessage}
                  </div>
                </div>
              </div>
            )}

            <button
              onClick={handleSubmit}
              disabled={isLoading || !notesContent}
              style={{
                position: 'absolute',
                bottom: '2rem',
                right: '2rem',
                padding: '0.8rem 2rem',
                fontSize: '0.9rem',
                fontWeight: 600,
                color: '#1b5e20',
                background: '#ffffff',
                border: 'none',
                borderRadius: '50px',
                cursor: isLoading || !notesContent ? 'not-allowed' : 'pointer',
                fontFamily: 'Gabarito, sans-serif',
                transition: 'all 0.3s ease',
                boxShadow: '0 8px 24px rgba(0, 0, 0, 0.2)',
                textTransform: 'uppercase',
                letterSpacing: '0.5px',
                opacity: (isLoading || !notesContent) ? 0.5 : 1,
                zIndex: 100
              }}
              onMouseEnter={(e) => !isLoading && notesContent && (e.target.style.boxShadow = '0 12px 32px rgba(0, 0, 0, 0.3)')}
              onMouseLeave={(e) => !isLoading && notesContent && (e.target.style.boxShadow = '0 8px 24px rgba(0, 0, 0, 0.2)')}
              title="Analyze project data with the engine"
            >
              {isLoading ? 'Analyzing...' : 'Find Where To Build'}
            </button>
          </>
        )}
        
        {mode === 'engineering-board' && (
          <WhiteboardTilesComponent isVisible={mode === 'engineering-board'} />
        )}
      </div>
    </div>
  )
}
