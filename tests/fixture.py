"""Only run on the isolated Docker fixture. All media and credentials are synthetic."""
import json, sys, time
from urllib.request import Request, urlopen
from urllib.error import HTTPError

url = 'http://jf-first-test:8096'
headers = {'Authorization':'MediaBrowser Client="test", Device="test", DeviceId="demo", Version="1.0"',
           'Content-Type':'application/json'}
def req(path,body=None,expected=None):
    try:
        with urlopen(Request(url+path,headers=headers,data=json.dumps(body).encode() if body is not None else None),timeout=45) as response:
            data=response.read()
            if expected: raise AssertionError('Expected rejection on '+path)
            return json.loads(data) if data else None
    except HTTPError as error:
        if expected and error.code in expected: return
        print(error.code,path.split('?')[0],error.read()[:180])
        raise

for _ in range(30):
    try:
        info=req('/System/Info/Public')
        if isinstance(info,dict) and isinstance(info.get("StartupWizardCompleted"),bool):
            break
    except (OSError,ValueError):
        pass
    time.sleep(1)
else:
    raise TimeoutError("Jellyfin startup timed out")
if not info["StartupWizardCompleted"]:
    req('/Startup/Configuration',dict(UICulture="fr",MetadataCountryCode="FR",PreferredMetadataLanguage="fr"))
    req('/Startup/User')
    req('/Startup/User',dict(Name='Demo',Password='local-fixture-123'))
    req('/Startup/Complete',{})
req('/Items/00000000000000000000000000000000/Similar',expected=(401,403))
auth=req('/Users/AuthenticateByName',dict(Username='Demo',Pw='local-fixture-123'))
headers['Authorization']+=', Token="'+auth['AccessToken']+'"'
admin=auth['User']['Id']
folders=req('/Library/VirtualFolders')
for name,path in [('movies','/samples'),('private','/private')]:
    if not any(x['Name']==name for x in folders):
        req('/Library/VirtualFolders?name='+name+'&collectionType=movies&refreshLibrary=false&paths='+path,{'LibraryOptions':{'EnableRealtimeMonitor':False,'EnableInternetProviders':False,'PathInfos':[{'Path':path}]}})
if not any(x['Name']=='movies' for x in folders): req('/Library/Refresh',{})
def items(t):
    return req('/Items?Recursive=true&CollapseBoxSetItems=false&IncludeItemTypes='+t)['Items']
for _ in range(40):
    movies={m['Name']:m['Id'] for m in items('Movie')}
    if len(movies)==7:break
    time.sleep(1)
assert len(movies)==7,movies
def collection(name,names):
    for box in items('BoxSet'):
        if box['Name']==name: return box['Id']
    return req('/Collections?Name='+name+'&Ids='+','.join(movies[k] for k in names),{})['Id']
main=collection('Example',['Gamma','Delta','Alpha','Beta','Hidden'])
def members(box,profile):
    return [m['Name'] for m in req('/Items?ParentId='+box+'&UserId='+profile)['Items'] if m['Type']=='Movie']
def similar(profile,source='Alpha',route='Items',limit=12):
    return req('/'+route+'/'+movies[source]+'/Similar?userId='+profile+'&limit='+str(limit)+'&fields=PrimaryImageAspectRatio,CanDelete')['Items']
req('/UserPlayedItems/'+movies['Beta']+'?userId='+admin,{})
def names(rows): return [r['Name'] for r in rows]
want=[n for n in members(main,admin) if n!='Alpha']
rows=similar(admin)
print('Expected',want,'actual',names(rows))
assert len(want)==4 and names(rows)[:len(want)]==want
assert all('CanDelete' in m for m in rows[:len(want)])
assert all(m.get('UserData',{}).get('Played') for m in rows if m['Name']=='Beta')
assert names(similar(admin,route='Movies',limit=2))==want[:2]
config='/Plugins/59b26f27-3d3a-4137-a4f5-e7b9d93fe9bf/Configuration'
assert req(config)['Enabled']
normal=names(similar(admin,'Other'))
req(config,dict(Enabled=False))
assert not req(config)['Enabled']
assert names(similar(admin,'Other'))==normal
req(config,dict(Enabled=True))
secondary=collection('Second',['Alpha','Beta','Extra'])
combined=list(dict.fromkeys(want+[n for n in members(secondary,admin) if n!='Alpha']))
assert names(similar(admin))[:len(combined)]==combined
uid=next((x for x in req('/Users') if x['Name']=='Viewer'),None) or req('/Users/New',{'Name':'Viewer','Password':'fixture-viewer-456'})
policy=uid['Policy']
policy.update(EnableAllFolders=False,EnabledFolders=[f['ItemId'] for f in req('/Library/VirtualFolders') if f['Name']!='private'])
req('/Users/'+uid['Id']+'/Policy',policy)
viewer=req('/Users/AuthenticateByName',dict(Username='Viewer',Pw='fixture-viewer-456'))
headers['Authorization']=headers['Authorization'].split(', Token=')[0]+', Token="'+viewer['AccessToken']+'"'
profile=viewer['User']['Id']
visible=names(items('Movie'))
print('Viewer',visible,members(main,profile),names(similar(profile)))
assert 'Hidden' not in visible and 'Alpha' in visible
assert 'Hidden' not in names(similar(profile))
assert names(similar(profile))[:len(combined)-1]==[n for n in combined if n!='Hidden']
assert 'Alpha' not in names(similar(profile))
assert len(names(similar(profile)))==len(set(names(similar(profile))))

# Exercise repeated lookups after switching to the restricted profile.
for _ in range(5):
    suggestions = names(similar(profile))
    assert 'Hidden' not in suggestions and 'Alpha' not in suggestions
    assert len(suggestions) == len(set(suggestions))
    assert suggestions[:len(combined)-1] == [n for n in combined if n != 'Hidden']
print('Repeated viewer requests preserve visibility and ordering')
