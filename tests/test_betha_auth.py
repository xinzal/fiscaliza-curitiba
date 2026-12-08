import io,sys,unittest,json
from email.message import Message
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit,parse_qs
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from betha_folha import PublicClient,new_anonymous_token,parse_anonymous_callback,Invalid,CALLBACK

# Only synthetic authorization values are used; no captured tokens.
VALID=CALLBACK+'#access_token=fixture-only&token_type=bearer&expires_in=120&scope=transparencia.public'
class AuthResponse:
    def __init__(self,location=VALID,code=303):self.location=location;self.code=code
    def open(self,req,timeout):
        self.req=req; h=Message();h['Location']=self.location
        raise HTTPError(req.full_url,self.code,'response',h,io.BytesIO(b''))
class ApiResponse:
    def __init__(self,status=200):self.status=status;self.requests=[]
    def open(self,req,timeout):
        self.requests.append(req)
        if self.status!=200:
            h=Message();h['Location']='https://example.invalid/';raise HTTPError(req.full_url,self.status,'response',h,io.BytesIO(b''))
        r=io.BytesIO(b'{"id":1494}');r.headers={'Content-Type':'application/json'};return r
class AuthTests(unittest.TestCase):
    def test_public_flow(self):
        o=AuthResponse();self.assertEqual(new_anonymous_token(o),('fixture-only',120));q=parse_qs(urlsplit(o.req.full_url).query);self.assertEqual(q['access_mode'],['anonymous']);self.assertEqual(q['scope'],['transparencia.public'])
    def test_wrong_callback(self):
        with self.assertRaises(Invalid):parse_anonymous_callback(VALID.replace('transparencia.betha.cloud','example.invalid'))
    def test_no_private_scope(self):
        with self.assertRaises(Invalid):parse_anonymous_callback(VALID.replace('scope=transparencia.public','scope=private'))
    def test_refusal(self):
        with self.assertRaises(Invalid):new_anonymous_token(AuthResponse(code=401))
    def test_token_reused_and_expiry(self):
        calls=[];now=[0];o=ApiResponse(); c=PublicClient(o,lambda _: (calls.append(True) or ('fixture-only',120)),lambda:now[0]);c('portal');c('menu');self.assertEqual(len(calls),1);self.assertEqual(o.requests[0].get_header('Authorization'),'Bearer fixture-only');now[0]=101;c('portal');self.assertEqual(len(calls),2)
    def test_refused_api_no_retries(self):
        o=ApiResponse(401);c=PublicClient(o,lambda _:('fixture-only',120));
        with self.assertRaises(HTTPError) as e:c('portal')
        self.assertNotIn('fixture-only',str(e.exception));self.assertEqual(len(o.requests),1)
    def test_only_known_routes(self):
        o=ApiResponse();c=PublicClient(o,lambda _:('fixture-only',120));
        with self.assertRaises(Invalid):c('https://example.invalid/')
        self.assertFalse(o.requests)
