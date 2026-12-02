import extras
import secrets, re, sqlite3, json, webbrowser, threading, os, uuid, html
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse
ROOT=Path(__file__).resolve().parent
DB=ROOT/'cinema.db'
PDFS=ROOT/'PDF_Tickets'
PDFS.mkdir(exist_ok=True)
ADMIN=os.environ.get('CINEMA_ADMIN_PASSWORD') or secrets.token_urlsafe(12)
RATES={'adult':100,'student':70,'child':50,'senior':60}
EXTRA=[('The Lion King','Анимация',88,'sKCr78MXSLixwmZ8DyJLrpMsd15.jpg'),('Frozen','Анимация',102,'kgwjIb2JDHRhNk13lmSxiClFjVk.jpg'),('Toy Story','Анимация',81,'uXDfjJbdP4ijW5hWSBrPrlKpxab.jpg'),('Finding Nemo','Анимация',100,'eHuGQ10FUzK1mdOY69wF5pGgEf5.jpg'),('The Matrix','Фантастика',136,'f89U3ADr1oiB1s9GkdPOEpXUk5H.jpg'),('Gladiator','Экшн',155,'ty8TGRuvJLPUmAR1H1nRIsgwvim.jpg'),('The Shawshank Redemption','Драма',142,'9cqNxx0GxF0bflZmeSMuL5tnGzr.jpg'),('Forrest Gump','Драма',142,'arw2vcBveWOVZr6pxd9XTd1TdQa.jpg'),('The Grand Budapest Hotel','Комедия',99,'eWdyYQreja6JGCzqHWXpWHDrrPo.jpg'),('Ratatouille','Анимация',111,'t3vaWRPSf6WjDSamIkKDs1iQWna.jpg'),('WALL·E','Анимация',98,'hbhFnRzzg6ZDmm8YAmxBnQpQIPh.jpg'),('Up','Анимация',96,'vpbaStTMt8qqXaEgnOR2EE4DNJk.jpg')]

MOVIES=[('Interstellar','Ғылыми фантастика',169,'gEU2QniE6E77NI6lCU6MxlNBvIx.jpg'),('Inception','Фантастика',148,'oYuLEt3zVCKq57qu2F8dT7NIa6f.jpg'),('The Dark Knight','Экшн',152,'qJ2tW6WMUDux911r6m7haRef0WH.jpg'),('Dune: Part Two','Фантастика',166,'1pdfLvkbY9ohJlCjQH2CZjjYVvJ.jpg'),('Avatar','Фантастика',162,'kyeqWdyUXW608qlYkRqosgbbJyK.jpg'),('Barbie','Комедия',114,'iuFNMS8U5cb6xfzi51Dbkovj7vM.jpg'),('Titanic','Драма',194,'9xjZS2rlVxm8SFx8kPC3aIGCOYQ.jpg'),('Oppenheimer','Драма',180,'ptpr0kGAckfQkJeJIt8st5dglvd.jpg'),('The Batman','Экшн',176,'74xTEgt7R36Fpooo50r9T25onhq.jpg'),('Spider-Man: No Way Home','Экшн',148,'1g0dhYtq4irTY1GPXvft6k4YLjm.jpg'),('Inside Out 2','Анимация',96,'vpnVM9B6NMmQpWeZvzLvDESb2QY.jpg'),('Coco','Анимация',105,'gGEsBPAijhVUFoiNpgZXqRVWJt2.jpg')]
def db():
 c=sqlite3.connect(DB,timeout=15); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); return c
def init():
 with db() as c:
  c.executescript((ROOT/'schema.sql').read_text())
  if c.execute('SELECT count(*) FROM movies').fetchone()[0]: return
  for title,genre,duration,poster in MOVIES:
   c.execute('INSERT OR IGNORE INTO genres(name) VALUES(?)',(genre,)); g=c.execute('SELECT id FROM genres WHERE name=?',(genre,)).fetchone()[0]; m=c.execute('INSERT INTO movies(title,duration,poster) VALUES(?,?,?)',(title,duration,poster)).lastrowid; c.execute('INSERT INTO movie_genres VALUES(?,?)',(m,g))
  for name in ['IMAX','Dolby Atmos','Comfort']:
   h=c.execute('INSERT INTO halls(name) VALUES(?)',(name,)).lastrowid
   c.executemany('INSERT INTO seats(hall_id,row_no,seat_no) VALUES(?,?,?)',[(h,r,s) for r in range(1,7) for s in range(1,9)])
  from datetime import date,timedelta
  for day in range(7):
   for m in range(1,13):
    h=(m-1)%3+1; hour=10+((m-1)//3)*4
    c.execute('INSERT INTO sessions(movie_id,hall_id,start,price) VALUES(?,?,?,?)',(m,h,f'{date.today()+timedelta(days=day)} {hour:02}:00',2500 if h==1 else 1800))
  c.executemany('INSERT INTO promos(code,percent) VALUES(?,?)',[('STUDENT30',30),('CINEMA50',50)]); c.execute("INSERT INTO employees(name,role) VALUES('Әкімші','admin')")
def upgrade():
 from datetime import date, timedelta
 with db() as c:
  if 'category' not in [r[1] for r in c.execute('PRAGMA table_info(tickets)')]: c.execute("ALTER TABLE tickets ADD COLUMN category TEXT NOT NULL DEFAULT 'adult'")
  for title,genre,duration,poster in EXTRA:
   if c.execute('SELECT 1 FROM movies WHERE title=?',(title,)).fetchone(): continue
   c.execute('INSERT OR IGNORE INTO genres(name) VALUES(?)',(genre,)); g=c.execute('SELECT id FROM genres WHERE name=?',(genre,)).fetchone()[0]
   m=c.execute('INSERT INTO movies(title,duration,poster) VALUES(?,?,?)',(title,duration,poster)).lastrowid; c.execute('INSERT INTO movie_genres VALUES(?,?)',(m,g))
  for i in range(4,13):
   name=f'Nova {i:02}'
   c.execute('INSERT OR IGNORE INTO halls(name) VALUES(?)',(name,)); h=c.execute('SELECT id FROM halls WHERE name=?',(name,)).fetchone()[0]
   c.executemany('INSERT OR IGNORE INTO seats(hall_id,row_no,seat_no) VALUES(?,?,?)',[(h,r,a) for r in range(1,7) for a in range(1,9)])
  c.executemany('INSERT OR IGNORE INTO promos(code,percent) VALUES(?,?)',[('NOVA10',10),('FAMILY15',15),('WEEKEND20',20)])
  # Replace only unbooked sessions from legacy timetable, preserve reservations.
  if not c.execute('SELECT 1 FROM sessions WHERE hall_id>3 LIMIT 1').fetchone(): c.execute('DELETE FROM sessions WHERE id NOT IN (SELECT session_id FROM tickets)')
  mids=[r[0] for r in c.execute('SELECT id FROM movies ORDER BY id')]
  for day in range(7):
   dt=date.today()+timedelta(days=day)
   for k in range(48):
    h=k%12+1; hour=10+(k//12)*4; m=mids[(k+day*5)%len(mids)]
    c.execute('INSERT OR IGNORE INTO sessions(movie_id,hall_id,start,price) VALUES(?,?,?,?)',(m,h,f'{dt} {hour:02}:00',2500 if h==1 else 1800+(h%3)*200))

def make_pdf(code):
 from reportlab.pdfgen import canvas
 from reportlab.lib.pagesizes import A5
 from reportlab.graphics.barcode.qr import QrCodeWidget
 from reportlab.graphics.shapes import Drawing
 from reportlab.graphics import renderPDF
 with db() as c:
  a=rows(c, "SELECT o.code,o.total,p.status,m.title,s.start,h.name hall,a.row_no,a.seat_no,t.category FROM orders o JOIN payments p ON p.order_id=o.id JOIN tickets t ON t.order_id=o.id JOIN sessions s ON s.id=t.session_id JOIN movies m ON m.id=s.movie_id JOIN halls h ON h.id=s.hall_id JOIN seats a ON a.id=t.seat_id WHERE o.code=?",(code,))
 if not a: raise ValueError('Ticket not found')
 dest=PDFS/(code+'.pdf'); tmp=PDFS/(code+'.tmp'); t=a[0]; w,h=A5; cv=canvas.Canvas(str(tmp),pagesize=A5)
 cv.setFillColorRGB(.06,.08,.16); cv.rect(0,h-130,w,130,fill=1,stroke=0); cv.setFillColorRGB(1,.8,.45); cv.setFont('Helvetica-Bold',24); cv.drawString(28,h-45,'CINEMAHUB GALAXY'); cv.setFont('Helvetica',12); cv.drawString(28,h-75,'E-TICKET / '+code)
 cv.setFillColorRGB(.08,.1,.18); cv.setFont('Helvetica-Bold',17); cv.drawString(28,h-165,t['title'][:40]); cv.setFont('Helvetica',12); cv.drawString(28,h-190,t['start']+'  |  '+t['hall']); cv.drawString(28,h-215,'Total: '+str(t['total'])+' KZT'); cv.drawString(28,h-235,'Status: '+('PAID (demo)' if t['status']=='Төленді' else 'PENDING (demo)'))
 for i,x in enumerate(a):
  if i and i%12==0: cv.showPage(); cv.setFont('Helvetica',12)
  cv.drawString(28,h-260-(i%12)*16,f"Row {x['row_no']} / Seat {x['seat_no']} / {x['category']}")
 with db() as c:
  food=rows(c,'SELECT f.name,i.qty,i.price FROM food_items i JOIN food_products f ON f.id=i.product_id JOIN orders o ON o.id=i.order_id WHERE o.code=?',(code,))
 if food:
  cv.showPage(); cv.setFont('Helvetica-Bold',18); cv.drawString(28,h-55,'CINEMA FOOD'); cv.setFont('Helvetica',12)
  for i,x in enumerate(food): cv.drawString(28,h-90-i*22,f"Item {i+1}: {x['qty']} x {x['price']} KZT")
  cv.drawString(28,h-300,'Pickup code: '+code)
 qr=QrCodeWidget(code); b=qr.getBounds(); d=Drawing(90,90,transform=[90/(b[2]-b[0]),0,0,90/(b[3]-b[1]),0,0]); d.add(qr); renderPDF.draw(d,cv,w-120,20); cv.setFont('Helvetica',9); cv.drawString(28,35,'Demo ticket. No actual bank payment.'); cv.save(); os.replace(tmp,dest); return dest

def rows(c,q,p=()): return [dict(r) for r in c.execute(q,p)]
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*a,**k): super().__init__(*a,directory=str(ROOT/'static'),**k)
 def reply(self,data,status=200):
  b=json.dumps(data,ensure_ascii=False).encode(); self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
 def end_headers(self):
  self.send_header('Cache-Control','no-store'); super().end_headers()
 def do_GET(self):
  path=urlparse(self.path).path
  if not path.startswith('/api/'): return super().do_GET()
  if path in ('/api/orders','/api/analytics','/api/food-admin') and not self.authorized(): return
  if path.startswith('/api/pdf/'):
   code=path.rsplit('/',1)[-1]
   if not re.fullmatch('[A-F0-9]{12}',code): return self.reply({'error':'Invalid code'},400)
   try:
    b=make_pdf(code).read_bytes(); self.send_response(200); self.send_header('Content-Type','application/pdf'); self.send_header('Content-Disposition',f'attachment; filename={code}.pdf'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
   except Exception: self.reply({'error':'PDF unavailable'},404)
   return
  try:
   with db() as c:
    extra=extras.get(c,path,rows)
    if extra is not None: return self.reply(extra)
    if path.startswith('/api/qr/'):
     import qrcode, qrcode.image.svg, io
     img=qrcode.make(path.split('/')[-1],image_factory=qrcode.image.svg.SvgPathImage); buf=io.BytesIO(); img.save(buf); b=buf.getvalue(); self.send_response(200); self.send_header('Content-Type','image/svg+xml'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b); return
    if path=='/api/promos': self.reply(rows(c,'SELECT code,percent FROM promos WHERE code NOT LIKE \'QUEST-%\'')); return
    if path.startswith('/api/promo/'): self.reply(rows(c,'SELECT code,percent FROM promos WHERE code=? AND code NOT IN (SELECT code FROM quest_rewards WHERE used=1)',(path.split('/')[-1],))); return
    if path=='/api/analytics':
     self.reply({'films':rows(c,"SELECT m.title,COUNT(t.id) booked,SUM(CASE WHEN p.status='Төленді' THEN 1 ELSE 0 END) paid FROM movies m LEFT JOIN sessions s ON s.movie_id=m.id LEFT JOIN tickets t ON t.session_id=s.id LEFT JOIN payments p ON p.order_id=t.order_id GROUP BY m.id ORDER BY booked DESC"),'methods':rows(c,"SELECT method,COUNT(*) n,SUM(amount) total FROM payments WHERE status='Төленді' GROUP BY method"),'days':rows(c,"SELECT substr(o.created,1,10) day,COUNT(*) n,SUM(o.total) total FROM orders o JOIN payments p ON p.order_id=o.id WHERE p.status='Төленді' GROUP BY day ORDER BY day")}); return
    if path=='/api/movies': self.reply(rows(c,'SELECT m.*,g.name genre FROM movies m JOIN movie_genres mg ON mg.movie_id=m.id JOIN genres g ON g.id=mg.genre_id')); return
    if path.startswith('/api/sessions/'):
     self.reply(rows(c,'SELECT s.*,h.name hall FROM sessions s JOIN halls h ON h.id=s.hall_id WHERE movie_id=? AND start>=datetime(\'now\',\'localtime\') ORDER BY start',(int(path.split('/')[-1]),))); return
    if path.startswith('/api/seats/'):
     sid=int(path.split('/')[-1]); self.reply(rows(c,'SELECT a.*, EXISTS(SELECT 1 FROM tickets t WHERE t.seat_id=a.id AND t.session_id=s.id) taken FROM seats a JOIN sessions s ON s.hall_id=a.hall_id WHERE s.id=? ORDER BY row_no,seat_no',(sid,))); return
    if path=='/api/orders': self.reply(rows(c,'SELECT o.*,c.name,c.phone,p.method,p.status payment_status,(SELECT group_concat(m.title || \' / \' || a.row_no || \'-\' || a.seat_no) FROM tickets t JOIN sessions s ON t.session_id=s.id JOIN movies m ON m.id=s.movie_id JOIN seats a ON a.id=t.seat_id WHERE t.order_id=o.id) details FROM orders o JOIN clients c ON c.id=o.client_id JOIN payments p ON p.order_id=o.id ORDER BY o.id DESC')); return
    if path.startswith('/api/ticket/'):
     code=path.split('/')[-1]; data=rows(c,'SELECT o.code,o.total,o.created,c.name,p.status,m.title,s.start,h.name hall,a.row_no,a.seat_no FROM orders o JOIN clients c ON c.id=o.client_id JOIN payments p ON p.order_id=o.id JOIN tickets t ON t.order_id=o.id JOIN sessions s ON s.id=t.session_id JOIN movies m ON m.id=s.movie_id JOIN halls h ON h.id=s.hall_id JOIN seats a ON a.id=t.seat_id WHERE o.code=?',(code,)); self.reply(data); return
    self.reply({'error':'Табылмады'},404)
  except Exception as e: self.reply({'error':str(e)},400)
 def authorized(self):
  if secrets.compare_digest(self.headers.get("X-Admin-Key", ""),ADMIN): return True
  self.reply({"error":"Әкімші құпиясөзі қажет"},403); return False
 def do_POST(self):
  if self.path in ("/api/pay","/api/stock","/api/collect") and not self.authorized(): return
  try:
   d=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
   with db() as c:
    c.execute('BEGIN IMMEDIATE')
    extra=extras.post(c,self.path,d)
    if extra is not None: return self.reply(extra)
    if self.path=='/api/pay':
     c.execute("UPDATE payments SET status='Төленді' WHERE order_id=?",(int(d['id']),)); code=c.execute('SELECT code FROM orders WHERE id=?',(int(d['id']),)).fetchone(); c.commit();
     if code: make_pdf(code[0])
     self.reply({'ok':True}); return
    if self.path!='/api/book': raise ValueError('Белгісіз сұраныс')
    name=d['name'].strip(); phone=d['phone'].strip(); ids=list(set(map(int,d['seats']))); sid=int(d['session']); method=d['method']
    if not name or len(phone)<7 or not ids or method not in ['QR','Карта','Қолма-қол']: raise ValueError('Мәліметтерді толық енгізіңіз')
    s=c.execute("SELECT * FROM sessions WHERE id=? AND start>=datetime('now','localtime')",(sid,)).fetchone()
    if not s: raise ValueError('Сеанс қолжетімсіз')
    for i in ids:
     if not c.execute('SELECT 1 FROM seats WHERE id=? AND hall_id=?',(i,s['hall_id'])).fetchone(): raise ValueError('Орын дұрыс емес')
     if c.execute('SELECT 1 FROM tickets WHERE session_id=? AND seat_id=?',(sid,i)).fetchone(): raise ValueError('Орын бос емес')
    promo=d.get('promo','').strip().upper(); p=c.execute('SELECT * FROM promos WHERE code=?',(promo,)).fetchone() if promo else None
    if promo and c.execute('SELECT 1 FROM quest_rewards WHERE code=? AND used=1',(promo,)).fetchone(): raise ValueError('Промокод қолданылған')
    if promo and not p: raise ValueError('Промокод жарамсыз')
    categories=d.get('categories',{}); cats=[categories.get(str(i),'adult') for i in ids]
    if any(x not in RATES for x in cats) or len(ids)>8: raise ValueError('Билет түрі жарамсыз немесе 8 билеттен көп')
    total=sum(s['price']*RATES[x]//100 for x in cats)*(100-(p['percent'] if p else 0))//100
    food=[]
    for key,value in d.get('food',{}).items():
     qty=int(value); product=c.execute('SELECT * FROM food_products WHERE id=?',(int(key),)).fetchone()
     if not product or not 1<=qty<=20 or qty>product['stock']: raise ValueError('Тағам саны қолжетімсіз')
     food.append((product,qty)); total+=product['price']*qty
    client=c.execute('INSERT INTO clients(name,phone) VALUES(?,?)',(name,phone)).lastrowid; code=uuid.uuid4().hex[:12].upper(); oid=c.execute('INSERT INTO orders(client_id,code,total,promo_id) VALUES(?,?,?,?)',(client,code,total,p['id'] if p else None)).lastrowid
    for product,qty in food:
     c.execute('UPDATE food_products SET stock=stock-? WHERE id=?',(qty,product['id'])); c.execute('INSERT INTO food_items VALUES(?,?,?,?)',(oid,product['id'],qty,product['price']))
    if food: c.execute('INSERT INTO food_pickups(order_id) VALUES(?)',(oid,))
    if promo: c.execute('UPDATE quest_rewards SET used=1 WHERE code=?',(promo,))
    c.executemany('INSERT INTO tickets(order_id,session_id,seat_id,category) VALUES(?,?,?,?)',[(oid,sid,i,cat) for i,cat in zip(ids,cats)]); c.execute('INSERT INTO payments(order_id,method,status,amount) VALUES(?,?,?,?)',(oid,method,'Күтуде',total)); c.commit(); make_pdf(code); self.reply({'code':code,'total':total})
  except Exception as e: self.reply({'error':str(e)},400)
if __name__=='__main__':
 init(); upgrade();
 with db() as c: extras.init_extra(c)
 server=ThreadingHTTPServer((os.environ.get('HOST','0.0.0.0' if os.environ.get('RENDER') else '127.0.0.1'),int(os.environ.get('PORT','8082'))),Handler); url=f'http://127.0.0.1:{server.server_port}'; print('CinemaHub GALAXY 5.2:',url,flush=True); print('ADMIN PASSWORD:',ADMIN,flush=True) if not os.environ.get('RENDER') else None; 
 if not os.environ.get('RENDER'): threading.Timer(.5,lambda:webbrowser.open(url)).start()
 server.serve_forever()
