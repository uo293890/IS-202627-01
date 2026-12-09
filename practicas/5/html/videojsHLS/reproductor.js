/* Las rutas siguen el formato de Wowza 4.8.17; la IP se obtiene de la pagina. */
const modo=document.body.dataset.modo || 'vod';
const recursos={vod:'videodemanda/mp4:sample.mp4/playlist.m3u8',abr:'abr/smil:conejo.smil/playlist.m3u8',live:'envivo/cam.stream/playlist.m3u8'};
const url=`http://${location.hostname}:1935/${recursos[modo]}`;
document.querySelector('#url').textContent=url;
const player=videojs('my-video',{html5:{vhs:{overrideNative:true}}});
player.src({src:url,type:'application/x-mpegURL'});
if(modo==='abr')player.hlsQualitySelector({displayCurrentQuality:true});
const historial=[];
function info(evento) {
  const niveles=player.qualityLevels ? player.qualityLevels() : [];
  const lista=Array.from({length:niveles.length},(_,i)=>({indice:i,ancho:niveles[i].width,alto:niveles[i].height,bitrate:niveles[i].bitrate}));
  const texto={evento,segundo:Number(player.currentTime().toFixed(2)),ancho:player.videoWidth(),alto:player.videoHeight(),calidadSeleccionada:niveles.selectedIndex,niveles:lista,error:player.error()?player.error().message:null};
  document.querySelector('#estado').textContent=JSON.stringify(texto,null,2);
  if(evento!=='timeupdate'){historial.push(texto);document.querySelector('#historial').textContent=JSON.stringify(historial.slice(-8),null,2);}
}
['loadedmetadata','playing','timeupdate','error','fullscreenchange'].forEach(e=>player.on(e,()=>info(e)));
if(player.qualityLevels)player.qualityLevels().on('change',()=>info('cambio de calidad'));
document.querySelector('#pausar').onclick=()=>player.paused()?player.play():player.pause();

// Recurso real solicitado por el navegador: permite relacionar _b con el SMIL.
const tituloRed=document.createElement('h2');tituloRed.textContent='Ultimos fragmentos solicitados';
const red=document.createElement('pre');red.id='peticiones';
document.querySelector('main').append(tituloRed,red);
const peticiones=[];
new PerformanceObserver(lista=>{
  for(const entrada of lista.getEntries()){
    if(/media_.*\.(ts|m4s)/.test(entrada.name))peticiones.push(entrada.name);
  }
  red.textContent=peticiones.slice(-5).join('\n');
}).observe({type:'resource',buffered:true});
