jest.mock('./api', () => ({ __esModule: true, default: { get: jest.fn(), request: jest.fn() } }))
let service, api, sdk, events
beforeEach(() => {
  jest.resetModules()
  events = {}
  sdk = {
    isAuthorized: true, musicUserToken: 'test-user-token',
    addEventListener: jest.fn((name, callback) => { events[name] = callback }),
    authorize: jest.fn(async () => { sdk.isAuthorized = true; sdk.musicUserToken = 'test-user-token' }),
    unauthorize: jest.fn(async () => { sdk.isAuthorized = false; sdk.musicUserToken = '' }),
  }
  global.window = { MusicKit: { configure: jest.fn(async () => sdk), Events: { authorizationStatusDidChange: 'auth-change' } } }
  api = require('./api').default
  api.get.mockImplementation(async path => ({ data: path.endsWith('developer-token') ? { developerToken: 'test-developer-token' } : { authorized: true } }))
  service = require('./music')
  service.adminSignedIn.value = false
})
afterEach(() => { delete global.window })
test('restores a saved connection after reload without asking for authorization', async () => {
  expect(service.musicConnected.value).toBe(false)
  await service.restoreMusic()
  expect(service.musicConnected.value).toBe(true)
  expect(service.musicState.value).toBe('connected')
  expect(sdk.authorize).not.toHaveBeenCalled()
  expect(sdk.unauthorize).not.toHaveBeenCalled()
  expect(api.get).toHaveBeenCalledWith('/apple-music/session', { headers: { 'Music-User-Token': 'test-user-token' } })
})
test('concurrent views share one initialization and restoration', async () => {
  await Promise.all([service.restoreMusic(), service.restoreMusic()])
  expect(window.MusicKit.configure).toHaveBeenCalledTimes(1)
  expect(api.get).toHaveBeenCalledTimes(2)
  await service.connectMusic()
  expect(sdk.authorize).not.toHaveBeenCalled()
  expect(window.MusicKit.configure).toHaveBeenCalledTimes(1)
})
test('disconnected initialization does not open an authorization popup', async () => {
  sdk.isAuthorized = false; sdk.musicUserToken = ''
  await service.restoreMusic()
  expect(service.musicState.value).toBe('disconnected')
  expect(sdk.authorize).not.toHaveBeenCalled()
  await service.connectMusic()
  expect(sdk.authorize).toHaveBeenCalledTimes(1)
  expect(service.musicConnected.value).toBe(true)
})
test('Apple requests work without an admin session and use this visitor token', async () => {
  await service.restoreMusic()
  api.request.mockResolvedValue({ data: { data: [] } })
  await expect(service.musicRequest('GET', '/playlists')).resolves.toEqual({ data: [] })
  expect(api.request).toHaveBeenCalledWith(expect.objectContaining({ headers: { 'Music-User-Token': 'test-user-token' } }))
  expect(service.adminSignedIn.value).toBe(false)
  expect(service.musicConnected.value).toBe(true)
})
test('actual Apple rejection requests reauthorization without silently signing out', async () => {
  await service.restoreMusic()
  api.request.mockRejectedValue({ response: { status: 401, headers: { 'x-amg-auth-reason': 'apple-user' }, data: { detail: 'Reconnect Apple Music.' } } })
  await expect(service.musicRequest('GET', '/playlists')).rejects.toThrow('Reconnect')
  expect(service.musicState.value).toBe('reauthorize')
  expect(sdk.unauthorize).not.toHaveBeenCalled()
  await service.connectMusic()
  expect(sdk.unauthorize).toHaveBeenCalledTimes(1)
  expect(sdk.authorize).toHaveBeenCalledTimes(1)
  expect(service.musicConnected.value).toBe(true)
})
test('SDK authorization errors identify Apple instead of using generic Unauthorized', async () => {
  sdk.isAuthorized = false; sdk.musicUserToken = ''
  sdk.authorize.mockRejectedValue(Object.assign(new Error('Unauthorized'), { name: 'AUTHORIZATION_ERROR' }))
  await expect(service.connectMusic()).rejects.toThrow('Apple Music declined')
  expect(service.adminSignedIn.value).toBe(false)
  expect(sdk.unauthorize).not.toHaveBeenCalled()
})
test('authorization events update the shared state', async () => {
  await service.restoreMusic()
  sdk.isAuthorized = false; sdk.musicUserToken = ''
  events['auth-change']()
  expect(service.musicConnected.value).toBe(false)
  expect(service.musicState.value).toBe('disconnected')
})

test('authorization events restore a visitor connection without admin sign-in', async () => {
  sdk.isAuthorized = false; sdk.musicUserToken = ''
  await service.restoreMusic()
  sdk.isAuthorized = true; sdk.musicUserToken = 'second-visitor-token'
  events['auth-change']()
  await service.restoreMusic()
  expect(api.get).toHaveBeenLastCalledWith('/apple-music/session', { headers: { 'Music-User-Token': 'second-visitor-token' } })
  expect(service.musicConnected.value).toBe(true)
  expect(service.adminSignedIn.value).toBe(false)
})
