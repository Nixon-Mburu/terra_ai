/**
 * Speech-to-Text Service using Web Speech API
 * Handles voice input and converts it to text for chat
 */

class VoiceInputManager {
  constructor() {
    // Get the SpeechRecognition API (with vendor prefixes for browser compatibility)
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    
    if (!SpeechRecognition) {
      console.warn('Speech Recognition API not supported in this browser');
      this.recognition = null;
    } else {
      this.recognition = new SpeechRecognition();
      this.setupRecognition();
    }
    
    this.isListening = false;
    this.transcript = '';
    this.onTranscriptCallback = null;
    this.onListeningStartCallback = null;
    this.onListeningStopCallback = null;
    this.onErrorCallback = null;
  }

  setupRecognition() {
    if (!this.recognition) return;

    // Language settings
    this.recognition.lang = 'en-US';
    this.recognition.continuous = true; // Keep listening, don't stop after pause
    this.recognition.interimResults = true; // Show results as speaking
    this.recognition.maxAlternatives = 3; // Get top 3 alternatives for better accuracy
    this.recognition.maxAutoRestartCount = 20; // Keep restarting up to 20 times
    
    // Silence timeout - longer wait for natural pauses (30 seconds)
    this.silenceTimeout = null;
    const silenceDuration = 30000; // 30 seconds of silence before auto-stop

    // Handle results
    this.recognition.onstart = () => {
      this.isListening = true;
      this.transcript = '';
      console.log('🎤 Listening started... Speak naturally, I\'ll listen for 30 seconds of silence before stopping');
      if (this.onListeningStartCallback) {
        this.onListeningStartCallback();
      }
    };

    this.recognition.onresult = (event) => {
      // Clear previous silence timeout
      if (this.silenceTimeout) {
        clearTimeout(this.silenceTimeout);
      }

      let interimTranscript = '';
      let finalTranscript = '';

      for (let i = event.resultIndex; i < event.results.length; i++) {
        const transcript = event.results[i][0].transcript;

        if (event.results[i].isFinal) {
          finalTranscript += transcript + ' ';
        } else {
          interimTranscript += transcript;
        }
      }

      // Combine final and interim results
      this.transcript = finalTranscript || interimTranscript;

      // Send transcript in real-time
      if (this.onTranscriptCallback) {
        this.onTranscriptCallback({
          transcript: this.transcript,
          isFinal: finalTranscript.length > 0,
        });
      }

      console.log(`Transcript: ${this.transcript} (Final: ${finalTranscript.length > 0})`);

      // Set a timeout to stop listening after silence
      this.silenceTimeout = setTimeout(() => {
        console.log('⏱️ Silence detected. Stopping listening...');
        this.stopListening();
      }, silenceDuration);
    };

    this.recognition.onend = () => {
      this.isListening = false;
      if (this.silenceTimeout) {
        clearTimeout(this.silenceTimeout);
      }
      console.log(`🎤 Listening stopped. Final transcript: "${this.transcript}"`);
      if (this.onListeningStopCallback) {
        this.onListeningStopCallback(this.transcript);
      }
    };

    this.recognition.onerror = (event) => {
      console.error('Speech Recognition error:', event.error);
      if (this.onErrorCallback) {
        this.onErrorCallback(event.error);
      }
    };
  }

  /**
   * Start listening for voice input
   */
  startListening() {
    if (!this.recognition) {
      console.error('Speech Recognition not supported');
      return false;
    }

    if (this.isListening) {
      console.warn('Already listening');
      return false;
    }

    try {
      this.transcript = '';
      this.recognition.start();
      return true;
    } catch (error) {
      console.error('Error starting recognition:', error);
      return false;
    }
  }

  /**
   * Stop listening for voice input
   */
  stopListening() {
    if (!this.recognition || !this.isListening) {
      return;
    }

    try {
      this.recognition.stop();
    } catch (error) {
      console.error('Error stopping recognition:', error);
    }
  }

  /**
   * Abort current listening session
   */
  abort() {
    if (!this.recognition) {
      return;
    }

    try {
      this.recognition.abort();
      this.isListening = false;
      this.transcript = '';
    } catch (error) {
      console.error('Error aborting recognition:', error);
    }
  }

  /**
   * Set callback for transcript updates
   * @param {Function} callback - Called with { transcript, isFinal }
   */
  onTranscript(callback) {
    this.onTranscriptCallback = callback;
  }

  /**
   * Set callback for when listening starts
   * @param {Function} callback - Called when recording starts
   */
  onListeningStart(callback) {
    this.onListeningStartCallback = callback;
  }

  /**
   * Set callback for when listening stops
   * @param {Function} callback - Called with final transcript when done
   */
  onListeningStop(callback) {
    this.onListeningStopCallback = callback;
  }

  /**
   * Set callback for errors
   * @param {Function} callback - Called with error message
   */
  onError(callback) {
    this.onErrorCallback = callback;
  }

  /**
   * Check if speech recognition is supported
   */
  isSupported() {
    return this.recognition !== null;
  }

  /**
   * Check if currently listening
   */
  getIsListening() {
    return this.isListening;
  }

  /**
   * Get current transcript
   */
  getTranscript() {
    return this.transcript;
  }
}

// Create and export singleton instance
export const voiceInputManager = new VoiceInputManager();

export default voiceInputManager;
