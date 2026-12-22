#!/usr/bin/env python3
"""Local multi-user TARANG server. Python 3.10+, standard library only."""
import argparse
import json
import mimetypes
import os
import sqlite3
import threading
import time
from collections import defaultdict, deque
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs, unquote
from backend.store import Store, Error, num
from backend import network, logistics, visibility

ROOT=Path(__file__).resolve().parent


class App:
    def __init__(self, db_path, demo=False, secure_cookie=False):
        self.store=Store(db_path)
        logistics.init(self.store)
        self.demo=demo
        self.secure_cookie=secure_cookie
        self.attempts=defaultdict(deque)
        self.lock=threading.Lock()
        if demo:
            self.store.seed_demo()
            logistics.seed(self.store)

    def limit_auth(self, remote):
        now=time.monotonic()
        with self.lock:
            for key in list(self.attempts):
                queue=self.attempts[key]
                while queue and queue[0]<now-900:
                    queue.popleft()
                if not queue:
                    del self.attempts[key]
            queue=self.attempts[remote]
            if len(queue)>=30:
                raise Error('Too many sign-in attempts. Try again in 15 minutes.',429)
            queue.append(now)

    def dispatch(self, method, path, data, token, query=None, remote='local'):
        """All ownership comes from the session, never a request user_id."""
        query=query or {}
        if path=='/api/config' and method=='GET':
            return {'demo':self.demo},None
        if path in ('/api/login','/api/register') and method=='POST':
            self.limit_auth(remote)
            if path=='/api/register':
                self.store.register(data)
            user,session=self.store.login(data.get('email'),data.get('password'))
            return {'user':user},session
        user=self.store.authenticate(token)
        if path=='/api/logout' and method=='POST':
            self.store.logout(token)
            return {'ok':True},''
        if path=='/api/me' and method=='GET':
            return {'user':user},None
        if path=='/api/profile' and method=='PUT':
            return {'user':self.store.profile(user['id'],data)},None
        if path=='/api/goods':
            if method=='GET':return {'goods':self.store.goods()},None
            if method=='POST':return {'good':self.store.add_good(data)},None
        if path=='/api/inventory':
            if method=='GET':return {'inventory':self.store.inventory(user['id'])},None
            if method=='PUT':return {'inventory':self.store.save_inventory(user,data)},None
            if method=='DELETE':
                gid=num(data.get('good_id'),'Good',1,100000000,True)
                self.store.delete_inventory(user['id'],gid)
                return {'inventory':self.store.inventory(user['id'])},None
        if path=='/api/suppliers' and method=='GET':
            try:
                gid=int(query.get('good_id',['0'])[0]);radius=float(query.get('radius_km',['100'])[0])
            except (ValueError,IndexError):raise Error('Invalid supplier search.')
            num(gid,'Good',1,100000000,True);num(radius,'Radius',1,2000)
            return {'suppliers':self.store.suppliers(user,gid,radius)},None
        if path=='/api/visibility':
            if method=='GET':return visibility.audience(self.store,user),None
            if method=='PUT':return visibility.update(self.store,user,data),None
        if path=='/api/dashboard' and method=='GET':
            return logistics.dashboard(self.store,user),None
        if path=='/api/logistics' and method=='GET':
            return logistics.graph(self.store,user),None
        if path=='/api/links' and method=='PUT':
            return logistics.save_link(self.store,user,data),None
        if path=='/api/scenarios':
            if method=='POST':return logistics.run_scenario(self.store,user,data),None
            if method=='GET':
                try:rid=int(query.get('id',['0'])[0])
                except (ValueError,IndexError):raise Error('Invalid scenario.')
                return logistics.get_run(self.store,user,rid),None
        if path=='/api/network' and method=='GET':
            return network.directory(self.store,user,query),None
        if path=='/api/business' and method=='GET':
            try:bid=int(query.get('id',['0'])[0])
            except (ValueError,IndexError):raise Error('Invalid business.')
            return {'business':network.business(self.store,bid,user)},None
        if path=='/api/threads' and method=='GET':
            return network.threads(self.store,user),None
        if path=='/api/messages':
            if method=='POST':return network.send_message(self.store,user,data),None
            if method=='GET':
                try:
                    peer=int(query.get('peer_id',['0'])[0]);after=int(query.get('after',['0'])[0])
                except (ValueError,IndexError):raise Error('Invalid message query.')
                return network.messages(self.store,user,peer,after),None
        if path=='/api/messages/read' and method=='POST':
            return network.mark_read(self.store,user,data),None
        if path=='/api/requests':
            if method=='GET':return network.requests(self.store,user),None
            if method=='POST':return network.create_request(self.store,user,data),None
            if method=='PUT':return network.transition(self.store,user,data),None
        if path=='/api/plan' and method=='POST':
            return self.store.plan(user,data),None
        raise Error('Not found.',404)


def make_handler(app):
    class Handler(BaseHTTPRequestHandler):
        server_version='TARANG'
        def headers_common(self):
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Referrer-Policy','strict-origin-when-cross-origin')
            self.send_header('X-Frame-Options','DENY')
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https://tile.openstreetmap.org; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")

        def reply(self, status, value, session=None):
            body=json.dumps(value,allow_nan=False).encode()
            self.send_response(status);self.headers_common()
            self.send_header('Content-Type','application/json; charset=utf-8')
            self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control','no-store')
            if session is not None:
                cookie=f'tarang_session={session}; Path=/; HttpOnly; SameSite=Lax; Max-Age={86400 if session else 0}'
                if app.secure_cookie:cookie+='; Secure'
                self.send_header('Set-Cookie',cookie)
            self.end_headers();self.wfile.write(body)

        def handle_request(self):
            parsed=urlsplit(self.path)
            if not parsed.path.startswith('/api/'):
                return self.serve_static(parsed.path)
            try:
                data={}
                if self.command!='GET':
                    # Browsers cannot forge this header cross-origin without a CORS preflight.
                    # We do not enable CORS. Also reject explicitly cross-origin requests.
                    if self.headers.get('X-Tarang-Request')!='1':
                        raise Error('Missing request protection header.',403)
                    origin=self.headers.get('Origin')
                    if origin and origin not in ('http://'+self.headers.get('Host',''),'https://'+self.headers.get('Host','')):
                        raise Error('Cross-origin requests are not allowed.',403)
                    if self.headers.get('Content-Type','').split(';')[0]!='application/json':
                        raise Error('Send a JSON request.',415)
                    try:length=int(self.headers.get('Content-Length','0'))
                    except ValueError:raise Error('Invalid request length.')
                    if not 0<length<=65536:raise Error('Request must be under 64 KB.',413)
                    try:
                        data=json.loads(self.rfile.read(length))
                        if not isinstance(data,dict):raise ValueError()
                    except (ValueError,UnicodeDecodeError):raise Error('Invalid JSON request.')
                cookie=SimpleCookie()
                try:cookie.load(self.headers.get('Cookie',''))
                except Exception:pass
                token=cookie['tarang_session'].value if 'tarang_session' in cookie else ''
                value,session=app.dispatch(self.command,parsed.path,data,token,parse_qs(parsed.query),self.client_address[0])
                self.reply(200,value,session)
            except Error as error:self.reply(error.status,{'error':str(error)})
            except sqlite3.Error:
                self.reply(503,{'error':'The database is busy. Please retry.'})
            except Exception:
                import traceback
                traceback.print_exc()
                self.reply(500,{'error':'Something went wrong. Please retry.'})

        def serve_static(self, path):
            if self.command not in ('GET','HEAD'):
                return self.reply(405,{'error':'Method not allowed.'})
            root=(ROOT/'dist').resolve()
            target=(root/unquote(path).lstrip('/')).resolve()
            if path=='/':target=root/'index.html'
            if not target.is_relative_to(root) or not target.is_file():
                return self.reply(404,{'error':'Not found.'})
            body=target.read_bytes()
            self.send_response(200);self.headers_common()
            self.send_header('Content-Type',mimetypes.guess_type(target)[0] or 'application/octet-stream')
            self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control','no-cache')
            self.end_headers()
            if self.command!='HEAD':self.wfile.write(body)

        do_GET=handle_request
        do_POST=handle_request
        do_PUT=handle_request
        do_DELETE=handle_request
        do_HEAD=handle_request
    return Handler


def network_addresses():
    """Discover local IPv4 addresses without contacting an external service."""
    import ipaddress
    import socket
    import subprocess
    candidates=[]
    try:
        result=subprocess.run(['ip','-j','-4','addr','show','up'],capture_output=True,text=True,timeout=2,check=True)
        for interface in json.loads(result.stdout):
            # Container bridges are not addresses other LAN devices can use.
            if interface.get('ifname','').startswith(('docker','br-','veth','virbr')):
                continue
            candidates.extend(a['local'] for a in interface.get('addr_info',[]) if a.get('scope')=='global')
    except (OSError,subprocess.SubprocessError,ValueError,KeyError):
        pass
    if not candidates:
        try:
            candidates.extend(a[4][0] for a in socket.getaddrinfo(socket.gethostname(),None,socket.AF_INET))
        except OSError:
            pass
    addresses=set()
    for candidate in candidates:
        try:
            address=ipaddress.IPv4Address(candidate)
            if not (address.is_loopback or address.is_unspecified or address.is_link_local or address.is_multicast):
                addresses.add(str(address))
        except ValueError:
            pass
    return sorted(addresses)


def print_addresses(host,port):
    print('\nTARANG is running',flush=True)
    if host=='0.0.0.0':
        print(f'  This computer: http://localhost:{port}',flush=True)
        addresses=network_addresses()
        for address in addresses:
            print(f'  Same network:  http://{address}:{port}',flush=True)
        if not addresses:
            print(f'  Network IP not detected. Run hostname -I, then open http://<your-IP>:{port}',flush=True)
        print('  Share a network address with devices on the same Wi-Fi or LAN.',flush=True)
    else:
        print(f'  Address: http://{host}:{port}',flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--demo',action='store_true',help='Seed clearly labelled demo accounts in a separate database.')
    parser.add_argument('--host',default=os.environ.get('HOST','127.0.0.1'))
    parser.add_argument('--port',type=int,default=int(os.environ.get('PORT','5173')))
    parser.add_argument('--db',default=os.environ.get('TARANG_DB'))
    args=parser.parse_args()
    db=args.db or ROOT/'data'/('demo.sqlite3' if args.demo else 'tarang.sqlite3')
    app=App(db,demo=args.demo,secure_cookie=os.environ.get('TARANG_SECURE_COOKIE')=='1')
    server=ThreadingHTTPServer((args.host,args.port),make_handler(app))
    print_addresses(args.host,server.server_port)
    print(f'  Database: {db}',flush=True)
    if args.demo:print('Demo mode: sample accounts use TarangDemo123! Do not expose demo mode publicly.',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()

if __name__=='__main__':main()
