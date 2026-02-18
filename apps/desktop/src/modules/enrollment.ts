export async function collectEnrollmentFrames(
  video: HTMLVideoElement,
  count: number,
  intervalMs: number
): Promise<string[]> {
  const canvas = document.createElement("canvas");
  const frames: string[] = [];

  for (let i = 0; i < count; i += 1) {
    await new Promise((resolve) => setTimeout(resolve, intervalMs));
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    const ctx = canvas.getContext("2d");
    if (!ctx) {
      continue;
    }
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    frames.push(canvas.toDataURL("image/jpeg", 0.85));
  }

  return frames;
}
