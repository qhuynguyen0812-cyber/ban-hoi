import {build} from 'esbuild'
import {readFileSync} from 'node:fs'

const license=readFileSync('node_modules/three/LICENSE','utf-8')
await build({
  entryPoints:['web/tableau.js'],outfile:'public/lib/tableau.js',minify:true,
  format:'esm',bundle:true,target:'es2022',legalComments:'inline',
  banner:{js:'/*! Three.js\n'+license+'*/'}
})
