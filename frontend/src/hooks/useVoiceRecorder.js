import { useCallback, useEffect, useRef, useState } from "react";
import { transcribeAudio } from "../api/client";

function pickMimeType() {
  if (typeof MediaRecorder === "undefined") return "";
  const candidates = [
    "audio/webm;codecs=opus",
    "audio/webm",
    "audio/mp4",
    "audio/ogg;codecs=opus",
  ];
  return candidates.find((t) => MediaRecorder.isTypeSupported(t)) || "";
}

export default function useVoiceRecorder({ onTranscript, onError }) {
  const [isRecording, setIsRecording] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);

  const recorderRef = useRef(null);
  const streamRef = useRef(null);
  const chunksRef = useRef([]);

  const stopTracks = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
  }, []);

  useEffect(() => {
    return () => {
      if (recorderRef.current && recorderRef.current.state !== "inactive") {
        recorderRef.current.stop();
      }
      stopTracks();
    };
  }, [stopTracks]);

  const startRecording = useCallback(async () => {
    if (isRecording || isTranscribing) return;
    if (!navigator?.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      onError?.("Voice recording is not supported in this browser.");
      return;
    }

    onError?.("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      chunksRef.current = [];

      const mimeType = pickMimeType();
      const recorder = mimeType
        ? new MediaRecorder(stream, { mimeType })
        : new MediaRecorder(stream);

      recorder.ondataavailable = (e) => {
        if (e.data && e.data.size > 0) {
          chunksRef.current.push(e.data);
        }
      };

      recorder.onstop = async () => {
        stopTracks();
        setIsRecording(false);

        const blobType = recorder.mimeType || "audio/webm";
        const blob = new Blob(chunksRef.current, { type: blobType });
        chunksRef.current = [];

        if (blob.size === 0) {
          onError?.("No audio captured. Please try speaking again.");
          return;
        }

        setIsTranscribing(true);
        try {
          const res = await transcribeAudio(blob);
          const text = (res?.text || "").trim();
          if (!text) {
            onError?.("Could not detect speech. Please try again.");
          } else {
            onTranscript?.(text);
          }
        } catch (err) {
          onError?.(err.message || "Voice transcription failed.");
        } finally {
          setIsTranscribing(false);
        }
      };

      recorderRef.current = recorder;
      recorder.start();
      setIsRecording(true);
    } catch (err) {
      stopTracks();
      if (err.name === "NotAllowedError" || err.name === "PermissionDeniedError") {
        onError?.("Microphone permission denied. Allow mic access in browser settings.");
      } else if (err.name === "NotFoundError") {
        onError?.("No microphone detected on this device.");
      } else {
        onError?.(err.message || "Unable to access microphone.");
      }
    }
  }, [isRecording, isTranscribing, onError, onTranscript, stopTracks]);

  const stopRecording = useCallback(() => {
    if (recorderRef.current && recorderRef.current.state === "recording") {
      recorderRef.current.stop();
    }
  }, []);

  const toggleRecording = useCallback(() => {
    if (isRecording) {
      stopRecording();
    } else {
      startRecording();
    }
  }, [isRecording, startRecording, stopRecording]);

  return {
    isRecording,
    isTranscribing,
    toggleRecording,
  };
}
