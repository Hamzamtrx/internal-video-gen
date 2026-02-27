/**
 * MTRX Video API Client
 */

const API_BASE = '/api';

async function request(endpoint, options = {}) {
  // Default 30 min timeout - video/image generation takes a long time
  // AbortController will cancel requests that exceed this, causing "signal aborted" errors
  const { timeout = 1800000, ...fetchOptions } = options;

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeout);

  try {
    const response = await fetch(`${API_BASE}${endpoint}`, {
      headers: {
        'Content-Type': 'application/json',
        ...fetchOptions.headers,
      },
      signal: controller.signal,
      ...fetchOptions,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.detail || `API error: ${response.status}`);
    }

    return response.json();
  } finally {
    clearTimeout(timeoutId);
  }
}

// ─── Health ──────────────────────────────────────────────────────────────────

export async function checkHealth() {
  return request('/health');
}

export async function getStatus() {
  return request('/status');
}

export async function resetAll() {
  return request('/reset', { method: 'POST' });
}

// ─── Brands ──────────────────────────────────────────────────────────────────

export async function listBrands() {
  return request('/brands');
}

export async function getBrand(brandId) {
  return request(`/brands/${brandId}`);
}

export async function createBrand(brandData) {
  return request('/brands', {
    method: 'POST',
    body: JSON.stringify(brandData),
  });
}

// ─── Angles ─────────────────────────────────────────────────────────────────

export async function generateAngles({ brandId, awareness, excludeAngles, skipResearch }) {
  return request('/angles/generate', {
    method: 'POST',
    body: JSON.stringify({
      brand_id: brandId,
      awareness,
      exclude_angles: excludeAngles || [],
      skip_research: skipResearch || false,
    }),
  });
}

// ─── Scripts ─────────────────────────────────────────────────────────────────

export async function listScripts() {
  return request('/scripts');
}

export async function getScript(scriptId) {
  return request(`/scripts/${scriptId}`);
}

export async function getClipsPreview(scriptId) {
  return request(`/scripts/${scriptId}/clips-preview`);
}

export async function updateScriptScenes(scriptId, scenes) {
  return request(`/scripts/${scriptId}/scenes`, {
    method: 'PUT',
    body: JSON.stringify({ scenes }),
  });
}

export async function generateScript({ brandId, formatType, awareness, angle, research, variation }) {
  return request('/scripts/generate', {
    method: 'POST',
    body: JSON.stringify({
      brand_id: brandId,
      format_type: formatType,
      awareness,
      angle,  // Full angle object
      research,  // Research data
      variation,
    }),
  });
}

export async function parseScript({ script, brandId }) {
  return request('/scripts/parse', {
    method: 'POST',
    body: JSON.stringify({
      script,
      brand_id: brandId,
    }),
  });
}

// ─── Avatars ─────────────────────────────────────────────────────────────────

export async function listAvatars() {
  return request('/avatars');
}

export async function listPreapprovedAvatars() {
  return request('/avatars/preapproved');
}

export async function generateAvatar({ gender, age, hair, clothing, background, twoPerson, numVariants, expression, videoStyle, ethnicity, build }) {
  return request('/avatars/generate', {
    method: 'POST',
    timeout: 600000,  // 10 minutes - kie.ai + HeyGen validation retries
    body: JSON.stringify({
      gender,
      age,
      hair,
      clothing,
      background,
      two_person: twoPerson,
      num_variants: numVariants,
      expression,
      video_style: videoStyle,
      ethnicity,
      build,
    }),
  });
}

export async function generatePodcastAvatars({ creators, numVariants = 1, formatType = 'podcast' }) {
  return request('/avatars/generate-podcast', {
    method: 'POST',
    timeout: 900000,  // 15 minutes - two avatars with kie.ai queue
    body: JSON.stringify({
      creators,
      num_variants: numVariants,
      format_type: formatType,
    }),
  });
}

export async function regenerateSingleAvatar({ creator, role = 'solo', formatType = 'podcast', notes = '' }) {
  return request('/avatars/regenerate-single', {
    method: 'POST',
    timeout: 300000,  // 5 minutes for single avatar
    body: JSON.stringify({
      creator,
      role,
      format_type: formatType,
      notes,
    }),
  });
}

export async function uploadAvatar(file) {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetch(`${API_BASE}/avatars/upload`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    throw new Error('Upload failed');
  }

  return response.json();
}

// ─── Video Clips ─────────────────────────────────────────────────────────────

export async function listClips(scriptId = null) {
  const params = scriptId ? `?script_id=${scriptId}` : '';
  return request(`/clips${params}`);
}

export async function deleteAllClips() {
  return request('/clips', { method: 'DELETE' });
}

export async function generateClips({ scriptId, avatarId, hostAvatarId, sceneNumbers, clipIds }) {
  return request('/clips/generate', {
    method: 'POST',
    timeout: 600000, // 10 minutes - video generation takes a long time
    body: JSON.stringify({
      script_id: scriptId,
      avatar_id: avatarId,
      host_avatar_id: hostAvatarId,
      scene_numbers: sceneNumbers,
      clip_ids: clipIds,
    }),
  });
}

export async function getManualInstructions(scriptId, avatarId) {
  return request(`/clips/instructions/${scriptId}/${avatarId}`);
}

export async function getStitchStatus() {
  return request('/clips/stitch/status');
}

export async function stitchClips(trimPoints = {}, crossfade = 0.3, onProgress = null) {
  // Start the stitch (returns immediately)
  const startResult = await request('/clips/stitch', {
    method: 'POST',
    body: JSON.stringify({ trim_points: trimPoints, crossfade }),
  });

  // If already processing or just started, poll for completion
  if (startResult.status === 'processing' || startResult.status === 'already_processing') {
    return new Promise((resolve, reject) => {
      const pollInterval = setInterval(async () => {
        try {
          const status = await getStitchStatus();

          // Report progress if callback provided
          if (onProgress && status.progress) {
            onProgress(status.progress, status.status);
          }

          if (status.status === 'complete') {
            clearInterval(pollInterval);
            resolve(status.result);
          } else if (status.status === 'error') {
            clearInterval(pollInterval);
            reject(new Error(status.error || 'Stitch failed'));
          }
          // Otherwise keep polling (status is 'processing' or 'starting')
        } catch (err) {
          clearInterval(pollInterval);
          reject(err);
        }
      }, 1000); // Poll every 1 second
    });
  }

  // Shouldn't happen, but return result if backend returns immediately
  return startResult;
}

// ─── Voice ───────────────────────────────────────────────────────────────────

export async function listVoices() {
  return request('/voices');
}

export async function generateVoice({ scriptId, voiceId, fullVoiceover, sceneNumber }) {
  return request('/voice/generate', {
    method: 'POST',
    body: JSON.stringify({
      script_id: scriptId,
      voice_id: voiceId,
      full_voiceover: fullVoiceover,
      scene_number: sceneNumber,
    }),
  });
}

export async function convertVoice({ videoPath, voiceId }) {
  return request('/voice/convert', {
    method: 'POST',
    body: JSON.stringify({
      video_path: videoPath,
      voice_id: voiceId,
    }),
  });
}

export async function speedUpVideo({ videoPath, speed }) {
  return request('/video/speed', {
    method: 'POST',
    body: JSON.stringify({
      video_path: videoPath,
      speed,
    }),
  });
}

// ─── Stitch & Finalize ───────────────────────────────────────────────────────

export async function stitchVideo({ transition, addCaptions, captionStyle, scriptId, voiceoverPath, musicPath }) {
  return request('/stitch', {
    method: 'POST',
    body: JSON.stringify({
      transition,
      add_captions: addCaptions,
      caption_style: captionStyle,
      script_id: scriptId,
      voiceover_path: voiceoverPath,
      music_path: musicPath,
    }),
  });
}

export async function listFinals() {
  return request('/final');
}

export async function trimVideo({ videoPath, cuts }) {
  return request('/video/trim', {
    method: 'POST',
    body: JSON.stringify({
      video_path: videoPath,
      cuts,
    }),
  });
}

// ─── Captions ─────────────────────────────────────────────────────────────────

export async function transcribeVideo(videoPath) {
  return request('/captions/transcribe', {
    method: 'POST',
    body: JSON.stringify({ video_path: videoPath }),
  });
}

export async function saveCaptions({ videoPath, captions, style }) {
  return request('/captions/save', {
    method: 'POST',
    body: JSON.stringify({
      video_path: videoPath,
      captions,
      style,
    }),
  });
}

export async function burnCaptions({ videoPath, captions, style, timingOffset, captionPosition, captionScale, highlightColor }) {
  return request('/captions/burn', {
    method: 'POST',
    body: JSON.stringify({
      video_path: videoPath,
      captions,
      style,
      timing_offset: timingOffset || 0,
      caption_position: captionPosition || 350,
      caption_scale: captionScale || 100,
      highlight_color: highlightColor || "#FFFF00",
    }),
  });
}

export async function uploadMusic(file) {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetch(`${API_BASE}/music/upload`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    throw new Error('Music upload failed');
  }

  return response.json();
}

export async function uploadVideo(file) {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetch(`${API_BASE}/video/upload`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    throw new Error('Video upload failed');
  }

  return response.json();
}

export async function uploadLogo(file) {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetch(`${API_BASE}/logo/upload`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    throw new Error('Logo upload failed');
  }

  return response.json();
}

export async function listLogos() {
  return request('/logos');
}

export async function addLogoToVideo({ videoPath, logoPath, position, size, margin }) {
  return request('/video/add-logo', {
    method: 'POST',
    body: JSON.stringify({
      video_path: videoPath,
      logo_path: logoPath,
      position,
      size,
      margin,
    }),
  });
}

export async function addMusicToVideo({ videoPath, musicPath, volume }) {
  return request('/video/add-music', {
    method: 'POST',
    body: JSON.stringify({
      video_path: videoPath,
      music_path: musicPath,
      volume: volume || 0.2,
    }),
  });
}

export async function addTextOverlay({ videoPath, text, duration, position, style, scale, width, radius }) {
  return request('/video/add-text', {
    method: 'POST',
    body: JSON.stringify({
      video_path: videoPath,
      text,
      duration: duration || 3.0,
      position: position || 18,  // % from top (integer)
      style: style || 'tiktok',
      scale: scale || 100,  // % scale for font size
      width: width || 80,  // % of video width
      radius: radius ?? 8,  // corner radius in pixels
    }),
  });
}

// ─── Audio Cleaning ──────────────────────────────────────────────────────────

export async function cleanAudio({ videoPath, noiseReduction, normalize, highPass, lowPass }) {
  return request('/audio/clean', {
    method: 'POST',
    body: JSON.stringify({
      video_path: videoPath,
      noise_reduction: noiseReduction ?? 0.21,
      normalize: normalize ?? true,
      high_pass: highPass ?? 80,
      low_pass: lowPass ?? 12000,
    }),
  });
}

// ─── B-Roll Images ───────────────────────────────────────────────────────────

export async function searchBrollImages({ query, count }) {
  return request('/broll/search', {
    method: 'POST',
    body: JSON.stringify({
      query,
      count: count || 5,
    }),
  });
}

export async function addBrollToVideo({ videoPath, imageUrl, startTime, duration, sizePercent = 50, position = 'bottom', animate = 'zoom_in' }) {
  return request(`/broll/add?video_path=${encodeURIComponent(videoPath)}&image_url=${encodeURIComponent(imageUrl)}&start_time=${startTime}&duration=${duration || 2.0}&size_percent=${sizePercent}&position=${position}&animate=${animate}`, {
    method: 'POST',
  });
}

export async function generateBrollImage({ prompt, style }) {
  return request('/broll/generate', {
    method: 'POST',
    body: JSON.stringify({
      prompt,
      style: style || 'cinematic',
    }),
  });
}

export async function generateBrollVideo({ prompt, duration = 5, aspectRatio = '9:16' }) {
  return request('/broll/generate-video', {
    method: 'POST',
    body: JSON.stringify({
      prompt,
      duration,
      aspect_ratio: aspectRatio,
    }),
  });
}

export async function generateDefinitionCard({ title, definition, duration = 4 }) {
  return request('/broll/generate-definition', {
    method: 'POST',
    body: JSON.stringify({
      title,
      definition,
      duration,
    }),
  });
}

export async function analyzeBrollFromScript({ scriptId, captions, totalDuration }) {
  return request('/broll/analyze', {
    method: 'POST',
    body: JSON.stringify({
      script_id: scriptId || null,
      captions: captions || null,
      total_duration: totalDuration || null,
    }),
  });
}

export async function getBrollLibrary() {
  return request('/broll/library');
}

export async function deleteBrollItem(itemId) {
  return request(`/broll/library/${encodeURIComponent(itemId)}`, {
    method: 'DELETE',
  });
}

// ─── B-Roll ──────────────────────────────────────────────────────────────────

export async function getBrollPrompts(scriptId, brandId) {
  const params = brandId ? `?brand_id=${brandId}` : '';
  return request(`/broll/prompts/${scriptId}${params}`);
}

// ─── Animated Avatar Pipeline ─────────────────────────────────────────────────

export async function startAnimatedPipeline({ scriptId, avatarId, voiceId, brollProvider }) {
  return request('/animated/generate', {
    method: 'POST',
    timeout: 900000,  // 15 minutes - HeyGen + video generation
    body: JSON.stringify({
      script_id: scriptId,
      avatar_id: avatarId,
      voice_id: voiceId || 'pFZP5JQG7iQjIQuC4Bku',
      broll_provider: brollProvider || 'grok',
    }),
  });
}

export async function getAnimatedPipelineStatus(pipelineId) {
  return request(`/animated/status/${pipelineId}`);
}

export async function listAnimatedPipelines() {
  return request('/animated/list');
}

export async function uploadAvatarToHeygen(avatarId) {
  return request(`/animated/upload-avatar?avatar_id=${avatarId}`, {
    method: 'POST',
  });
}

export async function testHeygenApi() {
  return request('/heygen/test', { method: 'POST' });
}

export async function listHeygenVoices() {
  return request('/heygen/voices');
}

// Step-by-step animated pipeline
export async function startHeygenVideo({ scriptId, avatarId, voiceId }) {
  return request('/animated/heygen-video', {
    method: 'POST',
    body: JSON.stringify({
      script_id: scriptId,
      avatar_id: avatarId,
      voice_id: voiceId || 'pFZP5JQG7iQjIQuC4Bku',
    }),
  });
}

export async function getHeygenVideoStatus(jobId) {
  return request(`/animated/heygen-video/${jobId}`);
}

// Replicate/SadTalker video generation (no content filtering)
export async function startReplicateVideo({ scriptId, avatarId, voiceId, model = 'sadtalker' }) {
  return request('/animated/replicate-video', {
    method: 'POST',
    body: JSON.stringify({
      script_id: scriptId,
      avatar_id: avatarId,
      voice_id: voiceId || 'pFZP5JQG7iQjIQuC4Bku',
      model,
    }),
  });
}

export async function getReplicateVideoStatus(jobId) {
  return request(`/animated/replicate-video/${jobId}`);
}

export async function testReplicateApi() {
  return request('/replicate/test', { method: 'POST' });
}

// Step-by-step B-roll generation
export async function startBrollGeneration({ scriptId, videoPath, provider = 'kling' }) {
  return request('/animated/broll', {
    method: 'POST',
    timeout: 900000,  // 15 minutes - multiple video generations
    body: JSON.stringify({
      script_id: scriptId,
      video_path: videoPath,
      provider,
    }),
  });
}

export async function getBrollGenerationStatus(jobId) {
  return request(`/animated/broll/${jobId}`);
}

// Step-by-step composite generation
export async function startComposite({ scriptId, heygenVideoPath, brollClips }) {
  return request('/animated/composite', {
    method: 'POST',
    timeout: 600000,  // 10 minutes - FFmpeg compositing
    body: JSON.stringify({
      script_id: scriptId,
      heygen_video_path: heygenVideoPath,
      broll_clips: brollClips,
    }),
  });
}

export async function getCompositeStatus(jobId) {
  return request(`/animated/composite/${jobId}`);
}

// Upload HeyGen video for B-roll compositing
export async function uploadHeygenVideo(file, scriptId = "uploaded") {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetch(`${API_BASE}/animated/upload-video?script_id=${scriptId}`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Upload failed' }));
    throw new Error(error.detail || 'Upload failed');
  }

  return response.json();
}

// ─── Stage VSL Pipeline ────────────────────────────────────────────────────────

export async function startStageVSL({ scriptId, avatarSpec, avatarId, hostAvatarId, voiceId, cameraAngles, withBroll, brollProvider, clipLimit, sceneNumber, clipId, creators }) {
  return request('/stage-vsl/generate', {
    method: 'POST',
    timeout: 1800000, // 30 minutes - parallel Kling generation can take a while
    body: JSON.stringify({
      script_id: scriptId,
      avatar_spec: avatarSpec,
      avatar_id: avatarId,
      host_avatar_id: hostAvatarId,
      voice_id: voiceId || 'pFZP5JQG7iQjIQuC4Bku',
      camera_angles: cameraAngles || ['medium'],
      with_broll: withBroll === true, // Default false - pure talking head
      broll_provider: brollProvider || 'grok',
      clip_limit: clipLimit,
      scene_number: sceneNumber,
      clip_id: clipId,
      creators: creators,
    }),
  });
}

export async function getStageVSLStatus(jobId) {
  return request(`/stage-vsl/status/${jobId}`);
}

export async function generateStageAvatar({ creatorSpec, cameraAngles }) {
  return request('/stage-vsl/generate-avatar', {
    method: 'POST',
    body: JSON.stringify({
      creator_spec: creatorSpec,
      camera_angles: cameraAngles || ['medium'],
    }),
  });
}

// List saved videos
export async function listAllVideos() {
  return request('/videos/all');
}

export async function listStageVSLVideos(scriptId) {
  return request(`/stage-vsl/videos/${scriptId}`);
}

export async function listDebateVideos(scriptId) {
  return request(`/debate/videos/${scriptId}`);
}

// Debate Ad Pipeline
export async function startDebateAd({ scriptId, avatarId, hostAvatarId, voiceId, clipLimit = null, sceneNumber = null, clipId = null }) {
  return request('/debate/generate', {
    method: 'POST',
    timeout: 1800000, // 30 minutes - parallel Kling generation can take a while
    body: JSON.stringify({
      script_id: scriptId,
      avatar_id: avatarId,
      host_avatar_id: hostAvatarId,
      voice_id: voiceId || 'pFZP5JQG7iQjIQuC4Bku',
      clip_limit: clipLimit,
      scene_number: sceneNumber,
      clip_id: clipId,  // For filtering to specific clip like "scene_07a"
    }),
  });
}

export async function getDebateAdStatus(jobId) {
  return request(`/debate/status/${jobId}`);
}

export function downloadDebateClips(scriptId) {
  // Trigger direct download via browser
  window.open(`${API_BASE}/debate/download/${scriptId}`, '_blank');
}

export async function listCrowdAvatars() {
  return request('/debate/crowd-avatars');
}

export async function generateCrowdClip({ avatarId, scriptId, reactionType }) {
  return request('/debate/generate-crowd-clip', {
    method: 'POST',
    body: JSON.stringify({
      avatar_id: avatarId,
      script_id: scriptId,
      reaction_type: reactionType,
    }),
  });
}

export async function getCrowdJobStatus(jobId) {
  return request(`/debate/crowd-job/${jobId}`);
}

export async function listCrowdClips(scriptId) {
  return request(`/debate/crowd-clips/${scriptId}`);
}

// ─── Pixar Pipeline ─────────────────────────────────────────────────────────

export async function listPixarCharacters() {
  return request('/pixar/characters');
}

export async function generatePixarImage({ characterType, pose = 'intro', numVariants = 1 }) {
  return request('/pixar/generate-image', {
    method: 'POST',
    timeout: 300000, // 5 minutes
    body: JSON.stringify({
      character_type: characterType,
      pose,
      num_variants: numVariants,
    }),
  });
}

export async function generatePixarScene({ characterType, dialogue = null }) {
  return request(`/pixar/generate-scene?character_type=${characterType}${dialogue ? `&dialogue=${encodeURIComponent(dialogue)}` : ''}`, {
    method: 'POST',
    timeout: 600000, // 10 minutes
  });
}

export async function startPixarPipeline({ scriptId = null, scenes = null }) {
  return request('/pixar/pipeline', {
    method: 'POST',
    timeout: 1800000, // 30 minutes
    body: JSON.stringify({
      script_id: scriptId,
      scenes,
    }),
  });
}

export async function getPixarJobStatus(jobId) {
  return request(`/pixar/status/${jobId}`);
}

export async function listPixarImages() {
  return request('/pixar/images');
}

export async function listPixarVideos() {
  return request('/pixar/videos');
}

export async function getPixarScript() {
  return request('/pixar/script');
}

// ─── Movie Animation API ─────────────────────────────────────────────────

export async function uploadMovieScript(file) {
  const formData = new FormData();
  formData.append('file', file);

  // Use AbortController for timeout (AI parsing can take 30-60 seconds)
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 120000); // 2 min timeout

  try {
    const response = await fetch(`${API_BASE}/comparison/upload`, {
      method: 'POST',
      body: formData,
      signal: controller.signal,
    });

    clearTimeout(timeoutId);

    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.detail || `Upload failed: ${response.status}`);
    }

    return response.json();
  } catch (err) {
    clearTimeout(timeoutId);
    if (err.name === 'AbortError') {
      throw new Error('Upload timed out - AI parsing took too long');
    }
    throw err;
  }
}

export async function getMovieStatus(jobId) {
  return request(`/comparison/status/${jobId}`);
}

export async function generateMovieImages(jobId, forceRegenerate = true, sequentialMode = true) {
  return request(`/comparison/generate-images?job_id=${jobId}&force_regenerate=${forceRegenerate}&sequential_mode=${sequentialMode}`, { method: 'POST', timeout: 600000 }); // 10 min
}

export async function generateMovieSceneImage(jobId, sceneNumber) {
  return request(`/comparison/generate-scene-image?job_id=${jobId}&scene_number=${sceneNumber}`, { method: 'POST', timeout: 300000 }); // 5 min
}

export async function generateMovieVideos(jobId) {
  return request(`/comparison/generate-videos?job_id=${jobId}`, { method: 'POST', timeout: 600000 }); // 10 min
}

export async function generateMovieSceneVideo(jobId, sceneNumber, provider = 'kling') {
  return request(`/comparison/generate-scene-video?job_id=${jobId}&scene_number=${sceneNumber}&provider=${provider}`, { method: 'POST', timeout: 300000 }); // 5 min
}

export async function listMovieImages(jobId) {
  return request(`/comparison/images/${jobId}`);
}

export async function listMovieVideos(jobId) {
  return request(`/comparison/videos/${jobId}`);
}

export async function stitchMovieVideos(jobId, crossfade = 0.3) {
  return request(`/comparison/stitch/${jobId}?crossfade=${crossfade}`, { method: 'POST', timeout: 300000 });
}

export async function upscaleMovieVideo(jobId, method = 'ffmpeg', targetHeight = 1920) {
  return request(`/comparison/upscale/${jobId}?method=${method}&target_height=${targetHeight}`, {
    method: 'POST',
    timeout: 600000, // 10 min for AI upscaling
  });
}

export async function answerMovieQuestions(jobId, answers) {
  return request('/comparison/answer-questions', {
    method: 'POST',
    body: JSON.stringify({ job_id: jobId, answers }),
  });
}

// Character reference management
export async function generateCharacterReference(jobId, characterName) {
  return request(`/comparison/generate-character-reference?job_id=${jobId}&character_name=${encodeURIComponent(characterName)}`, {
    method: 'POST',
    timeout: 300000, // 5 min
  });
}

export async function getCharacterReferences(jobId) {
  return request(`/comparison/references/${jobId}`);
}

export async function clearCharacterReferences(jobId, speaker = null) {
  const url = speaker
    ? `/comparison/references/${jobId}?speaker=${encodeURIComponent(speaker)}`
    : `/comparison/references/${jobId}`;
  return request(url, { method: 'DELETE' });
}

// ─── Notion Integration ───────────────────────────────────────────────────────

export async function testNotionConnection() {
  return request('/notion/test');
}

export async function getNotionQueue() {
  return request('/notion/queue');
}

export async function fetchNotionScript(pageId, googleDocUrl) {
  return request('/notion/fetch-script', {
    method: 'POST',
    body: JSON.stringify({
      page_id: pageId,
      google_doc_url: googleDocUrl,
    }),
  });
}

export async function fetchAllNotionScripts() {
  return request('/notion/fetch-all', {
    method: 'POST',
    timeout: 300000, // 5 minutes - fetching multiple Google Docs
  });
}

export async function updateNotionStatus(pageId, status) {
  return request('/notion/update-status', {
    method: 'POST',
    body: JSON.stringify({
      page_id: pageId,
      status,
    }),
  });
}

export async function generateNotionBatch(items) {
  return request('/notion/generate-batch', {
    method: 'POST',
    timeout: 1800000, // 30 minutes - batch video generation
    body: JSON.stringify({ items }),
  });
}

export async function getNotionBatchStatus(jobId) {
  return request(`/notion/batch-status/${jobId}`);
}

export default {
  checkHealth,
  getStatus,
  resetAll,
  listBrands,
  getBrand,
  createBrand,
  generateAngles,
  listScripts,
  getScript,
  getClipsPreview,
  updateScriptScenes,
  generateScript,
  parseScript,
  listAvatars,
  listPreapprovedAvatars,
  generateAvatar,
  generatePodcastAvatars,
  regenerateSingleAvatar,
  uploadAvatar,
  listClips,
  deleteAllClips,
  generateClips,
  getManualInstructions,
  stitchClips,
  getStitchStatus,
  listVoices,
  generateVoice,
  convertVoice,
  speedUpVideo,
  stitchVideo,
  listFinals,
  getBrollPrompts,
  trimVideo,
  transcribeVideo,
  saveCaptions,
  burnCaptions,
  uploadMusic,
  uploadVideo,
  uploadLogo,
  listLogos,
  addLogoToVideo,
  addMusicToVideo,
  addTextOverlay,
  cleanAudio,
  searchBrollImages,
  addBrollToVideo,
  generateBrollImage,
  generateBrollVideo,
  generateDefinitionCard,
  analyzeBrollFromScript,
  getBrollLibrary,
  deleteBrollItem,
  // Animated Pipeline
  startAnimatedPipeline,
  getAnimatedPipelineStatus,
  listAnimatedPipelines,
  uploadAvatarToHeygen,
  testHeygenApi,
  listHeygenVoices,
  // Step-by-step animated
  startHeygenVideo,
  getHeygenVideoStatus,
  // Replicate (no content filter)
  startReplicateVideo,
  getReplicateVideoStatus,
  testReplicateApi,
  // B-roll and composite
  startBrollGeneration,
  getBrollGenerationStatus,
  startComposite,
  getCompositeStatus,
  uploadHeygenVideo,
  // Stage VSL
  startStageVSL,
  getStageVSLStatus,
  generateStageAvatar,
  // Debate Ad
  startDebateAd,
  getDebateAdStatus,
  downloadDebateClips,
  listCrowdAvatars,
  generateCrowdClip,
  getCrowdJobStatus,
  listCrowdClips,
  // Pixar Pipeline
  listPixarCharacters,
  generatePixarImage,
  generatePixarScene,
  startPixarPipeline,
  getPixarJobStatus,
  listPixarImages,
  listPixarVideos,
  getPixarScript,
  // Movie Animation
  uploadMovieScript,
  getMovieStatus,
  generateMovieImages,
  generateMovieSceneImage,
  generateMovieVideos,
  generateMovieSceneVideo,
  listMovieImages,
  listMovieVideos,
  stitchMovieVideos,
  upscaleMovieVideo,
  answerMovieQuestions,
  generateCharacterReference,
  getCharacterReferences,
  clearCharacterReferences,
  // Saved videos
  listAllVideos,
  listStageVSLVideos,
  listDebateVideos,
  // Notion Integration
  testNotionConnection,
  getNotionQueue,
  fetchNotionScript,
  fetchAllNotionScripts,
  updateNotionStatus,
  generateNotionBatch,
  getNotionBatchStatus,
};
