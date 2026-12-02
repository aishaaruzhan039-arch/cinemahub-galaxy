import secrets, datetime, json
FOOD=[('🍿','Классикалық попкорн',1200,100),('🥤','Салқын сусын',700,100),('🍫','Шоколад',600,80),('🧒','Балалар комбо',1500,40),('🎓','Студент комбо',1900,40),('👪','Отбасылық комбо',4200,30),('🌭','Хот-дог',1100,50),('🧀','Начос',1400,50)]
QUEST=[('emoji','🦁 👑','The Lion King',['The Lion King','Coco','Frozen','Up']),('emoji','🚢 🧊 💔','Titanic',['Avatar','Titanic','Barbie','Dune']),('emoji','🤖 🌱 🌍','WALL·E',['WALL·E','Toy Story','Inception','Coco']),('poster','gEU2QniE6E77NI6lCU6MxlNBvIx.jpg','Interstellar',['Interstellar','Avatar','The Matrix','Dune']),('poster','iuFNMS8U5cb6xfzi51Dbkovj7vM.jpg','Barbie',['Coco','Barbie','Frozen','Up']),('actor','Леонардо ДиКаприо мен Кейт Уинслет қай фильмде бірге ойнады?','Titanic',['Titanic','Avatar','Barbie','Coco']),('actor','Киану Ривз Нео рөлін қай фильмде сомдады?','The Matrix',['The Matrix','Dune','Gladiator','Up']),('quiz','Қай фильмде Пандора ғаламшары көрсетіледі?','Avatar',['Avatar','Coco','Titanic','Frozen']),('quiz','Реми есімді аспаз егеуқұйрық туралы фильм?','Ratatouille',['Ratatouille','Up','Coco','Frozen']),('daily','Қай фильмде түс ішіндегі түс идеясы қолданылады?','Inception',['Inception','Titanic','Barbie','Up'])]
def init_extra(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS food_products(id INTEGER PRIMARY KEY, icon TEXT,name TEXT UNIQUE,price INTEGER CHECK(price>=0),stock INTEGER CHECK(stock>=0)); CREATE TABLE IF NOT EXISTS food_items(order_id INTEGER REFERENCES orders(id),product_id INTEGER REFERENCES food_products(id),qty INTEGER CHECK(qty>0),price INTEGER,PRIMARY KEY(order_id,product_id)); CREATE TABLE IF NOT EXISTS food_pickups(order_id INTEGER PRIMARY KEY REFERENCES orders(id),collected INTEGER DEFAULT 0); CREATE TABLE IF NOT EXISTS quest_players(token TEXT PRIMARY KEY,points INTEGER DEFAULT 0 CHECK(points>=0)); CREATE TABLE IF NOT EXISTS quest_answers(token TEXT REFERENCES quest_players(token),question INTEGER,day TEXT,correct INTEGER,PRIMARY KEY(token,question,day)); CREATE TABLE IF NOT EXISTS quest_rewards(code TEXT PRIMARY KEY,token TEXT REFERENCES quest_players(token),used INTEGER DEFAULT 0);''')
 c.executemany('INSERT OR IGNORE INTO food_products(icon,name,price,stock) VALUES(?,?,?,?)',FOOD)
def get(c,path,rows):
 if path=='/api/food': return rows(c,'SELECT * FROM food_products')
 if path=='/api/food-admin': return rows(c,'SELECT o.code,p.status,f.collected,group_concat(a.name || " × " || i.qty) items FROM food_pickups f JOIN orders o ON o.id=f.order_id JOIN payments p ON p.order_id=o.id JOIN food_items i ON i.order_id=o.id JOIN food_products a ON a.id=i.product_id GROUP BY o.id')
 if path=='/api/quest': return [dict(id=i,kind=x[0],prompt=x[1],options=x[3]) for i,x in enumerate(QUEST)]
 return None
def post(c,path,d):
 if path=='/api/stock':
  n=int(d['stock']); assert 0<=n<=100000; c.execute('UPDATE food_products SET stock=? WHERE id=?',(n,int(d['id']))); return {'ok':True}
 if path=='/api/collect':
  r=c.execute("UPDATE food_pickups SET collected=1 WHERE collected=0 AND order_id IN (SELECT o.id FROM orders o JOIN payments p ON p.order_id=o.id WHERE o.code=? AND p.status='Төленді')",(d['code'],)); return {'ok':bool(r.rowcount)}
 if not path.startswith('/api/quest/'): return None
 token=d.get('token','');
 if not isinstance(token,str) or len(token)!=48 or any(x not in '0123456789abcdef' for x in token): token=secrets.token_hex(24)
 c.execute('INSERT OR IGNORE INTO quest_players(token) VALUES(?)',(token,)); result={'token':token}
 if path.endswith('/answer'):
  i=int(d['id']); assert 0<=i<len(QUEST); day=datetime.date.today().isoformat() if QUEST[i][0]=='daily' else 'once'; correct=int(d['answer']==QUEST[i][2]); r=c.execute('INSERT OR IGNORE INTO quest_answers VALUES(?,?,?,?)',(token,i,day,correct)); result.update(correct=bool(correct),new=bool(r.rowcount));
  if r.rowcount and correct: c.execute('UPDATE quest_players SET points=points+10 WHERE token=?',(token,))
 if path.endswith('/reward'):
  r=c.execute('UPDATE quest_players SET points=points-100 WHERE token=? AND points>=100',(token,));
  if not r.rowcount: raise ValueError('100 ұпай қажет')
  code='QUEST-'+secrets.token_hex(5).upper(); c.execute('INSERT INTO promos(code,percent) VALUES(?,10)',(code,)); c.execute('INSERT INTO quest_rewards(code,token) VALUES(?,?)',(code,token)); result['code']=code
 result['points']=c.execute('SELECT points FROM quest_players WHERE token=?',(token,)).fetchone()[0]; result['rewards']=[r[0] for r in c.execute('SELECT code FROM quest_rewards WHERE token=? AND used=0',(token,))]; return result
