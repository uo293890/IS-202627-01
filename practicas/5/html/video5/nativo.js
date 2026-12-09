const video = document.querySelector('#video');
const estado = document.querySelector('#estado');
const formatos = {mp4:'video/mp4', webm:'video/webm', ogv:'video/ogg'};
function actualizar() {
  if (video.videoWidth) { video.width = video.videoWidth; video.height = video.videoHeight; }
  estado.textContent = JSON.stringify({fuente:video.currentSrc.split('/').pop(),ancho:video.videoWidth,alto:video.videoHeight,duracion:video.duration,segundo:Number(video.currentTime.toFixed(2)),pausado:video.paused,error:video.error ? {codigo:video.error.code,mensaje:video.error.message} : null}, null, 2);
}
['loadedmetadata','timeupdate','playing','pause','error','seeked'].forEach(evento => video.addEventListener(evento,actualizar));
for (const [extension,mime] of Object.entries(formatos)) {
  const fila=document.createElement('tr');
  for (const texto of [mime,video.canPlayType(mime)||'sin soporte anunciado']) { const celda=document.createElement('td');celda.textContent=texto;fila.append(celda); }
  document.querySelector('#compatibilidad').append(fila);
  document.querySelector(`[data-source="${extension}"]`).onclick=()=>{video.src=`big_buck_bunny.${extension}`;video.load();video.play().catch(actualizar);};
}
document.querySelector('#avanzar').onclick=()=>{video.currentTime=Math.min(40,video.duration-1);video.play().catch(actualizar);};
