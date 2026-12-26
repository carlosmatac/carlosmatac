// One-off: land as a grid of dots (Natural Earth, 1:50m), one patch for Europe and one around St. Louis.
const fs=require('fs'),t=require('topojson-client'),g=require('d3-geo');
const w=JSON.parse(fs.readFileSync(require.resolve('world-atlas/land-50m.json')));const land=t.feature(w,w.objects.land);
const patch=(rot,scale,tr,box,step,cities)=>{const p=g.geoMercator().center(rot).scale(scale).translate(tr);const dots=[];let r=0;
 for(let y=box[1];y<=box[3];y+=step*.866,r++)for(let x=box[0]+(r%2?step/2:0);x<=box[2];x+=step)if(g.geoContains(land,p.invert([x,y])))dots.push([Math.round(x),Math.round(y)]);
 return{dots,cities:Object.fromEntries(Object.entries(cities).map(([k,c])=>[k,p(c).map(Math.round)]))}};
const eu=patch([6.5,45.2],1080,[654,234],[330,24,976,496],13,{granada:[-3.5986,37.1773],brno:[16.6068,49.1951],munich:[11.582,48.1351],madrid:[-3.7038,40.4168]});
const us=patch([-90.2,38.6],620,[125,250],[24,110,270,400],13,{stl:[-90.199,38.627]});
fs.writeFileSync(process.argv[2],JSON.stringify({eu,us}));console.log(eu.dots.length,us.dots.length,eu.cities,us.cities);
