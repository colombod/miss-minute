import {eveChannel} from 'eve/channels/eve'
import {localDev} from 'eve/channels/auth'

// Only the localhost test client is allowed. No remote badge access.
export default eveChannel({auth:[localDev()]})
