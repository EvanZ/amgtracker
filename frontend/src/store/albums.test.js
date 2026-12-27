import { createPinia, setActivePinia } from 'pinia'
import { useAlbumsStore } from './albums'
import { albumsApi } from '../services/api'

jest.mock('../services/api', () => ({ albumsApi: { getAlbums: jest.fn() } }))

const response = (id, page = 1) => ({
  items: [{ id, band_name: 'Test Band', album_name: 'Test Album', genre: 'Metal' }],
  page, size: 20, total: 40, pages: 2
})

beforeEach(() => {
  setActivePinia(createPinia())
  jest.clearAllMocks()
})

test('search resets pagination, preserves filters, and remains active on the next page', async () => {
  const store = useAlbumsStore()
  store.pagination.page = 3
  store.filters.year = 2026
  store.albums = [{ id: 99 }]
  albumsApi.getAlbums.mockResolvedValueOnce(response(1))
  await store.setFilters({ search: '  silver  ' })
  expect(albumsApi.getAlbums).toHaveBeenLastCalledWith(1, 20, { search: 'silver', year: 2026 })
  expect(store.albums.map(album => album.id)).toEqual([1])

  albumsApi.getAlbums.mockResolvedValueOnce(response(2, 2))
  store.pagination.page = 2
  await store.fetchAlbums()
  expect(albumsApi.getAlbums).toHaveBeenLastCalledWith(2, 20, { search: 'silver', year: 2026 })
  expect(store.albums.map(album => album.id)).toEqual([1, 2])
})

test('clearing search keeps other filters; clearing all removes search too', async () => {
  const store = useAlbumsStore()
  store.filters = { ...store.filters, search: 'silver', year: 2026 }
  albumsApi.getAlbums.mockResolvedValue(response(1))
  await store.setFilters({ search: '' })
  expect(albumsApi.getAlbums).toHaveBeenLastCalledWith(1, 20, { year: 2026 })
  await store.setFilters({ search: 'silver' })
  await store.clearFilters()
  expect(albumsApi.getAlbums).toHaveBeenLastCalledWith(1, 20, {})
  expect(store.filters.search).toBe('')
})

test('a late response from an old search cannot replace the new results', async () => {
  const store = useAlbumsStore()
  let finishOld
  albumsApi.getAlbums.mockImplementationOnce(() => new Promise(resolve => { finishOld = resolve }))
  const oldRequest = store.setFilters({ search: 'old' })
  albumsApi.getAlbums.mockResolvedValueOnce(response(2))
  await store.setFilters({ search: 'new' })
  finishOld(response(1))
  await oldRequest
  expect(store.albums.map(album => album.id)).toEqual([2])
  expect(store.loading).toBe(false)
})

test('a stale failure does not clear the current loading state or display an error', async () => {
  const store = useAlbumsStore()
  let failOld, finishNew
  albumsApi.getAlbums.mockImplementationOnce(() => new Promise((_, reject) => { failOld = reject }))
  const oldRequest = store.setFilters({ search: 'old' })
  albumsApi.getAlbums.mockImplementationOnce(() => new Promise(resolve => { finishNew = resolve }))
  const newRequest = store.setFilters({ search: 'new' })
  failOld(new Error('Old request failed'))
  await oldRequest
  expect(store.error).toBeNull()
  expect(store.loading).toBe(true)
  finishNew(response(2))
  await newRequest
  expect(store.loading).toBe(false)
})
