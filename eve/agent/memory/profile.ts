import {defineMemory} from 'eve/memory'
import {fileMemory} from 'eve/memory/file'
import {byPrincipal} from 'eve/memory/scope'
export default defineMemory({
  description:'Only save explicitly requested stable personal preferences.',
  provider:fileMemory(),scope:byPrincipal
})
