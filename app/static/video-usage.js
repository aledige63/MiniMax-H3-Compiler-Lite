// Old positive activations remain explicit use; inactive never means excluded.
export function videoCutUsage(video, continuity={}) {
  if(video.cut_usage!=null)return video.cut_usage;
  return video.guidance?.enabled===true||Boolean(continuity.video_id&&continuity.video_id===video.id)?'use':'';
}

export function setVideoCutUsage(draft, video, choice) {
  if(!['','use','exclude'].includes(choice))throw new Error('Invalid video usage');
  if(choice)video.cut_usage=choice;else delete video.cut_usage;
  const guide=video.role!=='continuation';
  if(guide)video.guidance??={enabled:false,mappings:[],prompt_en:''};
  if(video.guidance)video.guidance.enabled=choice==='use'&&guide;
  video.confirmed=false;
  if(choice!=='use'&&draft.continuity?.video_id===video.id)draft.continuity.video_id=null;
}
