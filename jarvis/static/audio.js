// Microphone recording, voice playback and volume levels.
let context, micAnalyser, outAnalyser, stream, recorder, source;
const samples = new Uint8Array(1024);

export function unlockAudio() {
  context ??= new AudioContext();
  if (!outAnalyser) {
    outAnalyser = context.createAnalyser();
    outAnalyser.fftSize = 1024;
    outAnalyser.connect(context.destination);
  }
  return context.resume();
}

export function level(which) {
  const analyser = which === "mic" ? micAnalyser : outAnalyser;
  if (!analyser) return 0;
  analyser.getByteTimeDomainData(samples);
  let sum = 0;
  for (const v of samples) sum += ((v - 128) / 128) ** 2;
  return Math.min(1, Math.sqrt(sum / samples.length) * 4);
}

export async function startRecording() {
  if (!navigator.mediaDevices?.getUserMedia) throw new Error("This browser cannot record audio. Type instead.");
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
  } catch (error) {
    throw new Error(error.name === "NotAllowedError"
      ? "Microphone access was denied. Allow it in the address bar, or type instead."
      : "No working microphone was found. Type instead.");
  }
  micAnalyser = context.createAnalyser();
  micAnalyser.fftSize = 1024;
  context.createMediaStreamSource(stream).connect(micAnalyser);
  const chunks = [];
  recorder = new MediaRecorder(stream);
  recorder.ondataavailable = (e) => chunks.push(e.data);
  const current = recorder;
  recorder.finished = new Promise((resolve) => {
    current.onstop = () => resolve(new Blob(chunks, { type: current.mimeType }));
  });
  recorder.start();
}

export async function stopRecording() {
  if (!recorder) return null;
  const current = recorder;
  recorder = null;
  current.stop();
  const blob = await current.finished;
  stream.getTracks().forEach((track) => track.stop());
  micAnalyser = null;
  return blob;
}

export async function play(arrayBuffer, signal) {
  const buffer = await context.decodeAudioData(arrayBuffer);
  if (signal.aborted) return;
  await new Promise((resolve) => {
    source = context.createBufferSource();
    source.buffer = buffer;
    source.connect(outAnalyser);
    source.onended = resolve;
    signal.addEventListener("abort", () => source.stop(), { once: true });
    source.start();
  });
}
