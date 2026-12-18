// Bundle eve's internal package imports so Vercel's file tracer cannot omit
// transitive modules from the standalone WebSocket function.
import {build} from 'esbuild'
await build({
  stdin:{contents:"export {Client} from 'eve/client'",resolveDir:process.cwd()},
  bundle:true,platform:'node',format:'esm',target:'node24',minify:true,
  outfile:'lib/eve-client.mjs',
  banner:{js:"import {createRequire} from 'node:module';const require=createRequire(import.meta.url);"}
})
