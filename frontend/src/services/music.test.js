jest.mock('./api', () => ({ __esModule: true, default: { get: jest.fn(), request: jest.fn() } }))
let service, api, sdk, events
function tokenFor(expiresAt) { return 'header.' + Buffer.from(JSON.stringify({ exp: Math.floor(expiresAt / 1000) })).toString('base64url') + '.signature' }
beforeEach(() => {
  jest.resetModules()
  events = {}
  sdk = {
    isAuthorized: true, musicUserToken: 'test-user-token',
    addEventListener: jest.fn((name, callback) => { events[name] = callback }),
    authorize: jest.fn(async () => { sdk.isAuthorized = true; sdk.musicUserToken = 'test-user-token' }),
    unauthorize: jest.fn(async () => { sdk.isAuthorized = false; sdk.musicUserToken = '' }),
    setQueue: jest.fn(async () => {}),
    play: jest.fn(async () => { sdk.isPlaying = true }),
    pause: jest.fn(async () => { sdk.isPlaying = false }),
    skipToNextItem: jest.fn(async () => {}),
    skipToPreviousItem: jest.fn(async () => {}),
  }
  global.window = { MusicKit: { configure: jest.fn(async () => sdk), Events: { authorizationStatusDidChange: 'auth-change' } } }
  api = require('./api').default
  api.get.mockImplementation(async path => ({ data: path.endsWith('developer-token') ? { developerToken: tokenFor(Date.now() + 3600000) } : { authorized: true } }))
  service = require('./music')
  service.adminSignedIn.value = false
})
afterEach(() => { jest.restoreAllMocks(); delete global.window })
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

test('an hours-old tab renews the developer token before opening consent', async () => {
  sdk.isAuthorized = false; sdk.musicUserToken = ''
  await service.restoreMusic()
  const later = Date.now() + 7200000
  jest.spyOn(Date, 'now').mockReturnValue(later)
  sdk.authorize.mockImplementation(async () => {
    const config = window.MusicKit.configure.mock.calls.at(-1)[0]
    const claims = JSON.parse(Buffer.from(config.developerToken.split('.')[1], 'base64url').toString())
    expect(claims.exp * 1000).toBeGreaterThan(later)
    sdk.isAuthorized = true; sdk.musicUserToken = 'test-user-token'
  })
  await service.connectMusic()
  expect(window.MusicKit.configure).toHaveBeenCalledTimes(2)
  expect(sdk.authorize).toHaveBeenCalledTimes(1)
  expect(service.musicConnected.value).toBe(true)
})
test('renewal preserves saved Apple authorization without another consent prompt', async () => {
  await service.restoreMusic()
  jest.spyOn(Date, 'now').mockReturnValue(Date.now() + 7200000)
  await Promise.all([service.restoreMusic(), service.restoreMusic()])
  expect(window.MusicKit.configure).toHaveBeenCalledTimes(2)
  expect(sdk.authorize).not.toHaveBeenCalled()
  expect(sdk.unauthorize).not.toHaveBeenCalled()
  expect(service.musicConnected.value).toBe(true)
})
test('a denied saved account check offers explicit reauthorization', async () => {
  const failure = { response: { status: 403, headers: { 'x-amg-auth-reason': 'apple-permission' }, data: { detail: 'Apple Music denied this request.' } } }
  api.get.mockImplementation(async path => {
    if (path.endsWith('developer-token')) return { data: { developerToken: tokenFor(Date.now() + 3600000) } }
    throw failure
  })
  await expect(service.restoreMusic()).rejects.toThrow('denied')
  expect(service.musicState.value).toBe('reauthorize')
  expect(service.musicConnected.value).toBe(false)
  expect(sdk.unauthorize).not.toHaveBeenCalled()
  api.get.mockResolvedValue({ data: { authorized: true } })
  await service.connectMusic()
  expect(sdk.unauthorize).toHaveBeenCalledTimes(1)
  expect(sdk.authorize).toHaveBeenCalledTimes(1)
  expect(service.musicConnected.value).toBe(true)
})
test('a playlist-specific denial does not clear a working Apple session', async () => {
  await service.restoreMusic()
  api.request.mockRejectedValue({ response: { status: 403, headers: { 'x-amg-auth-reason': 'apple-permission' }, data: { detail: 'Permission denied for this playlist.' } } })
  await expect(service.musicRequest('POST', '/playlists/add', {})).rejects.toThrow('this playlist')
  expect(service.musicConnected.value).toBe(true)
  expect(sdk.unauthorize).not.toHaveBeenCalled()
})
test('album playback uses the existing visitor authorization without a second sign-in', async () => {
  await service.restoreMusic()
  await service.playAlbum('12345')
  expect(sdk.setQueue).toHaveBeenCalledWith({ album: '12345' })
  expect(sdk.play).toHaveBeenCalledTimes(1)
  expect(sdk.authorize).not.toHaveBeenCalled()
  expect(service.musicPlaybackAlbumId.value).toBe('12345')
  await service.controlPlayback('pause')
  expect(sdk.pause).toHaveBeenCalledTimes(1)
  await service.controlPlayback('next')
  expect(sdk.skipToNextItem).toHaveBeenCalledTimes(1)
})
test('album playback does not open consent when Apple Music is disconnected', async () => {
  sdk.isAuthorized = false; sdk.musicUserToken = ''
  await service.restoreMusic()
  await expect(service.playAlbum('12345')).rejects.toThrow('Connect Apple Music first')
  expect(sdk.setQueue).not.toHaveBeenCalled()
  expect(sdk.authorize).not.toHaveBeenCalled()
})
