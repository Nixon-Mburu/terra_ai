import { ElevenLabsClient } from '@elevenlabs/elevenlabs-js';

// Initialize ElevenLabs client with API key from environment.
// Guarded so that any incompatibility in the browser doesn't crash the app.
let elevenlabs = null;
try {
  const apiKey = import.meta.env.VITE_ELEVEN_LABS_VOICE_RESPONSE_API;
  if (!apiKey) {
    console.warn('ElevenLabs voice response disabled: missing VITE_ELEVEN_LABS_VOICE_RESPONSE_API');
  } else {
    elevenlabs = new ElevenLabsClient({
      apiKey,
    });
  }
} catch (err) {
  console.error('Failed to initialize ElevenLabsClient. Voice responses will be disabled.', err);
}

// Voice configurations for different speaker profiles
export const VOICE_PROFILES = {
  // Calm, restrained female voice - early 20s, bright and youthful
  calmFemale: {
    voiceId: 'EXAVITQu4vr4xnSDxMaL', // Young female voice
    settings: {
      stability: 0.75,        // Higher stability = more consistent, reserved delivery (0-1)
      similarityBoost: 0.85,  // Higher similarity = truer to voice character (0-1)
    },
    pitchAdjust: 1.2,        // Higher pitch for youthful tone
    speedAdjust: 0.9,        // Moderate-slow speech rate
  },
  // Professional male voice
  professionalMale: {
    voiceId: 'JBFqnCBsd6RMkjVDRZzb',
    settings: {
      stability: 0.7,
      similarityBoost: 0.75,
    },
    pitchAdjust: 0.9,
    speedAdjust: 0.9,
  },
};

/**
 * Convert text to speech using ElevenLabs API and play the audio
 * @param {string} text - The text to convert to speech
 * @param {string} profile - Voice profile name ('calmFemale' or 'professionalMale')
 * @returns {Promise<void>}
 */
export const playVoiceResponse = async (
  text,
  profile = 'calmFemale'
) => {
  return new Promise((resolve, reject) => {
    try {
      if (!elevenlabs) {
        console.warn('playVoiceResponse called but ElevenLabs client is not available. Skipping audio.');
        resolve();
        return;
      }

      if (!text || text.trim().length === 0) {
        console.warn('playVoiceResponse: No text provided');
        resolve();
        return;
      }

      const voiceProfile = VOICE_PROFILES[profile] || VOICE_PROFILES.calmFemale;
      const { voiceId, settings } = voiceProfile;

      console.log(`Converting text to speech with ${profile} profile...`);
      console.log(`Text preview: ${text.substring(0, 100)}...`);

      // Call ElevenLabs API
      elevenlabs.textToSpeech.convert(voiceId, {
        text: text,
        modelId: 'eleven_multilingual_v2',
        outputFormat: 'mp3_44100_128',
        voiceSettings: {
          stability: settings.stability,
          similarityBoost: settings.similarityBoost,
        },
      }).then((audio) => {
        // Handle different response types from ElevenLabs API
        let audioBuffer;
        
        if (audio instanceof Blob) {
          audioBuffer = audio;
        } else if (audio instanceof ArrayBuffer) {
          audioBuffer = new Blob([audio], { type: 'audio/mpeg' });
        } else if (audio instanceof Uint8Array) {
          audioBuffer = new Blob([audio], { type: 'audio/mpeg' });
        } else if (typeof audio === 'object' && audio.arrayBuffer) {
          // Response has arrayBuffer method
          audio.arrayBuffer().then(buffer => {
            audioBuffer = new Blob([buffer], { type: 'audio/mpeg' });
            playAudio(audioBuffer);
          });
          return;
        } else {
          audioBuffer = new Blob([audio], { type: 'audio/mpeg' });
        }

        playAudio(audioBuffer);

        function playAudio(audioBlob) {
          const audioUrl = URL.createObjectURL(audioBlob);
          const audioElement = new Audio(audioUrl);
          
          console.log('Audio generated successfully. Playing...');
          
          // Setup event handlers
          const onCanPlay = () => {
            audioElement.removeEventListener('canplay', onCanPlay);
            audioElement.play().catch((err) => {
              console.error('Play error:', err);
              reject(err);
            });
          };
          
          const onEnded = () => {
            audioElement.removeEventListener('ended', onEnded);
            audioElement.removeEventListener('error', onError);
            URL.revokeObjectURL(audioUrl);
            console.log('Audio playback completed');
            resolve();
          };
          
          const onError = (e) => {
            audioElement.removeEventListener('canplay', onCanPlay);
            audioElement.removeEventListener('ended', onEnded);
            URL.revokeObjectURL(audioUrl);
            console.error('Audio error:', e);
            reject(e);
          };
          
          audioElement.addEventListener('canplay', onCanPlay);
          audioElement.addEventListener('ended', onEnded);
          audioElement.addEventListener('error', onError);
        }
      }).catch((error) => {
        console.error('ElevenLabs API error:', error);
        reject(error);
      });

    } catch (error) {
      console.error('Error in playVoiceResponse:', error);
      reject(error);
    }
  });
};

/**
 * Stop any ongoing speech synthesis
 */
export const stopVoiceResponse = () => {
  console.log('Stopping voice response');
};

/**
 * Check if speech synthesis is supported
 * @returns {boolean}
 */
export const isSpeechSynthesisSupported = () => {
  return true; // ElevenLabs is always available with API
};

export default {
  playVoiceResponse,
  stopVoiceResponse,
  isSpeechSynthesisSupported,
  VOICE_PROFILES,
};
