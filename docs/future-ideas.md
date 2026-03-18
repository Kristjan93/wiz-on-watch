# Future Implementation Ideas

## WiZ Pro Cloud API Integration

Get light names, room names, and full building topology from the WiZ cloud instead of just numeric IDs.

**What it gives us:**
- Light names and room names (the ones set in the WiZ app)
- Building → floor → room → light hierarchy
- Remote control (not limited to local WiFi)

**What's needed:**
- A `clientId` from WiZ (unclear if available outside enterprise)
- OAuth 2.0 with PKCE flow using the user's WiZ account
- Token refresh every 3 hours

**API details:**
- GraphQL endpoint: `https://api.pro.wizconnected.com/api/graphql`
- OAuth token endpoint: `https://api.pro.wizconnected.com/api/oauth/token`
- Docs: https://docs.pro.wizconnected.com/#authorisation

## Replace pywizlight with Custom UDP Implementation

The local protocol is simple JSON-RPC over UDP on port 38899. Rolling our own removes the dependency on a sporadically maintained library.

**Key methods to implement:**
- `registration` — discovery via broadcast
- `getPilot` — get light state
- `setPilot` — set light state (color, brightness, scene)
- `getSystemConfig` — get MAC, room ID, firmware info

**Resources:**
- Protocol docs: https://github.com/UselessMnemonic/OpenWiz
- pywizlight source (reference): https://github.com/sbidy/pywizlight
