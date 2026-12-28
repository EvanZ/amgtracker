"""Production API: public catalog, administrator actions, and authenticated local ingestion."""
import hashlib
import hmac
import json
import logging
import os
import re
import secrets
import time
from contextlib import asynccontextmanager
from urllib.parse import quote
from fastapi import FastAPI, HTTPException, Request, Depends, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, Field
from src.db.database import Database
from src.db.storage import S3Catalog
from backend.api.apple_music import AppleMusicClient, AppleMusicError

logger=logging.getLogger(__name__)
ORIGIN=os.getenv('AMG_ORIGIN','https://amgtracker.toplines.app')
ADMIN_PASSWORD=os.getenv('AMG_ADMIN_PASSWORD') or os.getenv('AMG_OWNER_PASSWORD','')
INTERNAL_TOKEN=os.getenv('AMG_INTERNAL_TOKEN','')
SESSION_SECRET=os.getenv('AMG_SESSION_SECRET','')
ADMIN_SESSION_SECONDS=30*24*3600
client=AppleMusicClient()
db=None

@asynccontextmanager
async def lifespan(app):
    global db
    if not ADMIN_PASSWORD or not INTERNAL_TOKEN or not SESSION_SECRET:
        raise RuntimeError('Administrator, internal, and session secrets must be configured')
    db=Database()
    yield
    db.close()

app=FastAPI(title='AMG Tracker',lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)

@app.exception_handler(Exception)
async def server_error(request,exc):
    logger.error('Request failed: %s',type(exc).__name__)
    return JSONResponse({'detail':'The operation failed. Please retry; the previous published catalog remains available.'},status_code=503)

def same_origin(request):
    if request.headers.get('origin') != ORIGIN:
        raise HTTPException(403,'This action requires the app’s own browser session')

def admin(request:Request):
    cookie=request.cookies.get('amg_admin') or request.cookies.get('amg_owner','')
    expiry,_,signature=cookie.partition('.')
    expected=hmac.new(SESSION_SECRET.encode(),expiry.encode(),hashlib.sha256).hexdigest()
    if not SESSION_SECRET or not expiry.isdigit() or int(expiry)<time.time() or not hmac.compare_digest(signature,expected):
        raise HTTPException(401,'Sign in as the administrator to use this action',headers={'X-AMG-Auth-Reason':'admin-session'})
    if request.method not in ('GET','HEAD'):same_origin(request)

def internal(request:Request):
    if not INTERNAL_TOKEN or not hmac.compare_digest(request.headers.get('authorization',''),'Bearer '+INTERNAL_TOKEN):
        raise HTTPException(401,'Internal authorization required')

class Login(BaseModel):
    password:str=Field(max_length=256)

def admin_session_response(authenticated):
    response=JSONResponse({'authenticated':authenticated},headers={'Cache-Control':'no-store'})
    if authenticated:
        expiry=str(int(time.time())+ADMIN_SESSION_SECONDS)
        signature=hmac.new(SESSION_SECRET.encode(),expiry.encode(),hashlib.sha256).hexdigest()
        response.set_cookie('amg_admin',expiry+'.'+signature,secure=True,httponly=True,samesite='strict',max_age=ADMIN_SESSION_SECONDS,path='/api')
        response.delete_cookie('amg_owner',path='/api')
    return response

@app.post('/auth/login')
def login(body:Login,request:Request):
    same_origin(request)
    if not hmac.compare_digest(body.password,ADMIN_PASSWORD):raise HTTPException(401,'Incorrect administrator password')
    return admin_session_response(True)

@app.get('/auth/status')
def auth_status(request:Request):
    try:admin(request);authenticated=True
    except HTTPException:authenticated=False
    # Renew a valid session on app load; existing 12-hour cookies upgrade too.
    return admin_session_response(authenticated)

@app.post('/auth/logout')
def logout(request:Request):
    same_origin(request)
    response=JSONResponse({'authenticated':False});response.delete_cookie('amg_admin',path='/api');response.delete_cookie('amg_owner',path='/api');return response

@app.get('/health')
def health():
    return {'status':'ok','storage':'s3-parquet','albums':db.count_albums(),'generation':db.manifest['generation']}

@app.get('/albums')
def albums(page:int=1,size:int=20,genre:str|None=None,year:int|None=None,review_source:str|None=None,hasAppleMusic:bool|None=None,min_rating:float|None=None,search:str|None=None):
    if page<1 or not 1<=size<=100:raise HTTPException(422,'Invalid pagination')
    filters=dict(genre=genre,year=year,review_source=review_source,has_apple_music=hasAppleMusic,min_rating=min_rating,search=search)
    with db.lock:
        total=db.count_albums(**filters)
        return {'items':db.get_albums(limit=size,offset=(page-1)*size,**filters),'total':total,'page':page,'size':size,'pages':(total+size-1)//size}

@app.get('/albums/{album_id}')
def details(album_id:int):
    album=db.get_album_details(album_id)
    if not album:raise HTTPException(404,'Album not found')
    return album

@app.get('/albums/{album_id}/youtube')
def youtube_video(album_id:int):
    album=db.get_album_details(album_id)
    if not album:raise HTTPException(404,'Album not found')
    from backend.utils.youtube import get_youtube_embed_url
    try:
        embed_url=get_youtube_embed_url(album['band_name'],album['album_name'])
    except Exception as exc:
        logger.warning('YouTube lookup failed for album %s: %s',album_id,type(exc).__name__)
        raise HTTPException(503,'Video lookup is temporarily unavailable') from None
    return {'embed_url':embed_url}

@app.get('/albums/{album_id}/more-by-artist')
def more_by_artist(album_id:int):
    album=db.get_album_details(album_id)
    if not album:raise HTTPException(404,'Album not found')
    if not album.get('apple_music_id'):return {'items':[]}
    try:return {'items':client.recent_artist_albums(album['apple_music_id'])}
    except Exception as exc:
        logger.warning('Artist releases lookup failed for album %s: %s',album_id,type(exc).__name__)
        raise HTTPException(503,'Artist releases are temporarily unavailable') from None

@app.delete('/albums/{album_id}',dependencies=[Depends(admin)])
def delete_album(album_id:int):
    if not db.delete_album(album_id):raise HTTPException(404,'Album not found')
    return {'status':'success'}

@app.post('/albums',dependencies=[Depends(admin)])
def add_album(body:dict):return db.add_album(body)

@app.post('/albums/{album_id}/reviews',dependencies=[Depends(admin)])
def add_review(album_id:int,body:dict):return db.add_review({**body,'album_id':album_id})

@app.post('/albums/{album_id}/songs',dependencies=[Depends(admin)])
def add_song(album_id:int,body:dict):return db.add_song({**body,'album_id':album_id})

@app.get('/genres')
def genres():return {'genres':db.get_all_genres()}

@app.get('/review-sources')
def sources():return {'sources':db.get_review_sources()}

@app.get('/score-safety')
def score():return db.score_safety()

@app.get('/operations/status')
def operation_status():return db.storage.latest_status()

@app.get('/covers/{filename:path}')
def cover(filename:str):
    if '/' in filename or '\\' in filename or filename.startswith('.'):
        raise HTTPException(404)
    prefix='artwork/covers/' if filename.startswith('amg_') else 'snapshots/2026-12-27T150348Z/covers/'
    url=db.storage.s3.generate_presigned_url('get_object',Params={'Bucket':db.storage.bucket,'Key':prefix+filename},ExpiresIn=3600)
    return RedirectResponse(url,status_code=307,headers={'Cache-Control':'private, max-age=300'})

class Batch(BaseModel):
    items:list[dict]=Field(max_length=500)

@app.post('/internal/ingest',dependencies=[Depends(internal)])
def ingest(batch:Batch):return db.ingest(batch.items)

@app.get('/internal/catalog',dependencies=[Depends(internal)])
def internal_catalog():
    from src.db.database import rows
    with db.lock:
        db.refresh()
        return rows(db.conn,'SELECT id,band_name,album_name,apple_music_id,local_art_path FROM albums')

@app.post('/internal/status',dependencies=[Depends(internal)])
def internal_status(body:dict):
    return db.storage.record_status(bool(body.get('success')),str(body.get('message',''))[:500],body.get('run_id'))

@app.post('/scrape',dependencies=[Depends(admin)],status_code=202)
def scrape(body:dict|None=None):
    from backend.review_queue import enqueue_update
    try:
        message_id=enqueue_update()
    except Exception:
        raise HTTPException(503,'Could not confirm the review request. Please retry shortly.') from None
    return {'status':'Update requested; it will run when the worker is available.','request_id':message_id}

@app.get('/apple-music/developer-token')
def developer_token():
    if not client.is_configured():raise HTTPException(503,'Apple Music is not configured')
    return JSONResponse({'developerToken':client.developer_token},headers={'Cache-Control':'no-store'})

@app.get('/apple-music/status')
def apple_status():return {'configured':client.is_configured(),'success':client.is_configured(),'message':'Connect Apple Music for library and playlist actions.'}

@app.get('/apple-music/test',dependencies=[Depends(admin)])
def apple_test():
    client.request('catalog/us/genres',params={'limit':1})
    return {'status':'success','developer_authorized':True}

def music_user(request):
    token=request.headers.get('music-user-token')
    if not token or len(token)>8192:raise HTTPException(401,'Connect Apple Music first',headers={'X-AMG-Auth-Reason':'apple-user'})
    return token

def apple_access(request:Request):
    # Each visitor supplies their own Apple authorization; administrator access is unrelated.
    if request.method not in ('GET','HEAD'):same_origin(request)
    music_user(request)

def personal(request,path,method='GET',payload=None,params=None):
    try:
        kwargs={'user_token':music_user(request),'method':method,'payload':payload}
        if params is not None:kwargs['params']=params
        return client.request(path,**kwargs)
    except AppleMusicError as exc:
        if exc.status == 401:raise HTTPException(401,'Apple Music could not validate this authorization. Reconnect Apple Music.',headers={'X-AMG-Auth-Reason':'apple-user'}) from None
        if exc.status == 403:raise HTTPException(403,'Apple Music denied this request. Check your Apple Music subscription and app permission.',headers={'X-AMG-Auth-Reason':'apple-permission'}) from None
        raise HTTPException(502,'Apple Music could not complete the request') from None

@app.get('/apple-music/session',dependencies=[Depends(apple_access)])
def apple_session(request:Request):
    personal(request,'me/storefront')
    return JSONResponse({'authorized':True},headers={'Cache-Control':'no-store'})

@app.get('/apple-music/playlists',dependencies=[Depends(apple_access)])
def playlists(request:Request):
    return JSONResponse({'data':all_personal_playlists(request)},headers={'Cache-Control':'no-store'})

def all_personal_playlists(request):
    path='me/library/playlists'
    result=personal(request,path,params={'limit':100})
    items=list(result.get('data',[]))
    for page in range(10):
        next_path=result.get('next')
        if not next_path:break
        if not next_path.startswith('/v1/'+path+'?'):raise HTTPException(502,'Unexpected Apple Music pagination')
        result=personal(request,next_path[4:])
        items.extend(result.get('data',[]))
    else:raise HTTPException(503,'Too many playlists to list')
    return items

@app.get('/apple-music/albums/{album_id}/saved',dependencies=[Depends(apple_access)])
def album_saved(album_id:str,request:Request):
    if not re.fullmatch(r'[0-9]+',album_id):raise HTTPException(422,'Invalid album ID')
    return JSONResponse({'saved':library_album_saved(request,album_id)},headers={'Cache-Control':'no-store'})

def library_album_saved(request,album_id):
    result=personal(request,'catalog/us/albums/'+album_id,params={'include':'library'})
    albums=result.get('data') or []
    if not albums:raise HTTPException(404,'Apple Music album not found')
    return bool(albums[0].get('relationships',{}).get('library',{}).get('data'))

class AddMusic(BaseModel):
    album_id:str=Field(pattern=r'^\d+$')
    playlist_id:str|None=Field(default=None,pattern=r'^[A-Za-z0-9.\-]+$')

@app.post('/apple-music/library/add',dependencies=[Depends(apple_access)])
def add_library(body:AddMusic,request:Request):
    if library_album_saved(request,body.album_id):
        return JSONResponse({'success':True,'saved':True,'message':'Already saved in your library.'},headers={'Cache-Control':'no-store'})
    personal(request,'me/library?ids[albums]='+body.album_id,method='POST')
    return JSONResponse({'success':True,'saved':True,'message':'Album added to your library.'},headers={'Cache-Control':'no-store'})

@app.post('/apple-music/playlists/add',dependencies=[Depends(apple_access)])
def add_playlist(body:AddMusic,request:Request):
    if not body.playlist_id:raise HTTPException(422,'Select a playlist')
    try:album=client.get_album_details(body.album_id)
    except AppleMusicError:raise HTTPException(502,'Apple Music could not load this album') from None
    if not album:raise HTTPException(404,'Apple Music album not found')
    data=[{'id':str(track['apple_music_id']),'type':'songs'} for track in album['tracks'] if track.get('apple_music_id')]
    if not data:raise HTTPException(422,'This album has no tracks available to save')
    personal(request,'me/library/playlists/'+body.playlist_id+'/tracks',method='POST',payload={'data':data})
    return JSONResponse({'success':True,'message':'Album tracks added to your playlist.'},headers={'Cache-Control':'no-store'})

@app.websocket('/ws')
async def websocket(websocket:WebSocket):
    if websocket.headers.get('origin') != ORIGIN:
        await websocket.close(code=1008);return
    await websocket.accept()
    try:
        while True:
            await websocket.receive_text();await websocket.send_json({'type':'pong'})
    except WebSocketDisconnect:pass
