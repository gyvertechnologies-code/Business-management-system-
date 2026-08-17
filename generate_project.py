#!/usr/bin/env python3
"""Generate a production-ready electrical shop management system and zip it to Desktop."""
from pathlib import Path
import os
import shutil
import zipfile

PROJECT = "electrical-shop-system"
DESKTOP = Path.home() / "Desktop"
ROOT = DESKTOP / PROJECT
ZIP_PATH = DESKTOP / f"{PROJECT}.zip"

files = {
"README.md": r'''# Electrical Shop Management System

A Dockerized full-stack management system for 3 electric shops with isolated branch inventory, daily sales/expenses/transfers, JWT role-based access, and automated 9 PM reports via WhatsApp (Twilio) and email (Nodemailer).

## Stack
- Backend: Node.js, Express, Prisma, PostgreSQL, JWT, node-cron, Twilio, Nodemailer
- Frontend: React, Vite, TailwindCSS, Apple-inspired responsive UI with dark mode
- Runtime: Docker Compose

## Quick start
1. Unzip `electrical-shop-system.zip`.
2. Copy environment files:
   ```bash
   cp backend/.env.example backend/.env
   ```
3. Edit `backend/.env` with Twilio, SMTP, JWT, and report recipient values.
4. Start everything:
   ```bash
   docker-compose up --build
   ```
5. Open http://localhost:5173

## Demo login
The seed script creates:
- Admin: `admin@shops.local` / `Admin123!`
- Branch A Manager: `manager.a@shops.local` / `Manager123!`
- Branch B Manager: `manager.b@shops.local` / `Manager123!`
- Branch C Manager: `manager.c@shops.local` / `Manager123!`

## Useful commands
```bash
docker-compose exec backend npx prisma studio
docker-compose exec backend npm run prisma:migrate
docker-compose exec backend npm run seed
```

## Daily report
The backend schedules a report at 21:00 using `REPORT_TIMEZONE`. It includes total revenue, top 3 items, low stock alerts, and pending credit. You can trigger it manually:
```bash
curl -X POST http://localhost:4000/api/reports/daily/send -H "Authorization: Bearer <admin-token>"
```
''',
"docker-compose.yml": r'''services:
  postgres:
    image: postgres:16-alpine
    restart: unless-stopped
    environment:
      POSTGRES_USER: shop_admin
      POSTGRES_PASSWORD: shop_password
      POSTGRES_DB: electrical_shop
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U shop_admin -d electrical_shop"]
      interval: 5s
      timeout: 5s
      retries: 10

  backend:
    build: ./backend
    restart: unless-stopped
    env_file: ./backend/.env
    environment:
      DATABASE_URL: postgresql://shop_admin:shop_password@postgres:5432/electrical_shop?schema=public
    ports:
      - "4000:4000"
    depends_on:
      postgres:
        condition: service_healthy
    command: sh -c "npx prisma migrate deploy && npm run seed && npm start"

  frontend:
    build: ./frontend
    restart: unless-stopped
    ports:
      - "5173:5173"
    depends_on:
      - backend

volumes:
  postgres_data:
''',
"backend/Dockerfile": r'''FROM node:20-alpine
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY prisma ./prisma
RUN npx prisma generate
COPY src ./src
EXPOSE 4000
CMD ["npm", "start"]
''',
"backend/package.json": r'''{"scripts":{"start":"node src/server.js","dev":"nodemon src/server.js","prisma:migrate":"prisma migrate dev","seed":"node prisma/seed.js"},"dependencies":{"@prisma/client":"^5.22.0","bcryptjs":"^2.4.3","cors":"^2.8.5","dayjs":"^1.11.13","dotenv":"^16.4.5","express":"^4.21.1","express-rate-limit":"^7.4.1","helmet":"^8.0.0","jsonwebtoken":"^9.0.2","node-cron":"^3.0.3","nodemailer":"^6.9.15","twilio":"^5.3.4","zod":"^3.23.8"},"devDependencies":{"nodemon":"^3.1.7","prisma":"^5.22.0"},"prisma":{"seed":"node prisma/seed.js"},"type":"module"}
''',
"backend/.env.example": r'''NODE_ENV=production
PORT=4000
DATABASE_URL=postgresql://shop_admin:shop_password@postgres:5432/electrical_shop?schema=public
JWT_SECRET=replace-with-a-long-random-secret
REPORT_TIMEZONE=Asia/Kolkata
LOW_STOCK_THRESHOLD=10
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_WHATSAPP_FROM=whatsapp:+14155238886
REPORT_WHATSAPP_TO=whatsapp:+10000000000
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_SECURE=false
SMTP_USER=
SMTP_PASS=
REPORT_EMAIL_FROM="Electrical Shops <reports@example.com>"
REPORT_EMAIL_TO=owner@example.com
''',
"backend/prisma/schema.prisma": r'''generator client { provider = "prisma-client-js" }
datasource db { provider = "postgresql" url = env("DATABASE_URL") }

enum Role { ADMIN MANAGER }
enum PaymentStatus { PAID CREDIT PARTIAL }
enum TransferStatus { PENDING COMPLETED CANCELLED }

model User { id String @id @default(cuid()) email String @unique passwordHash String name String role Role @default(MANAGER) branchId String? branch Branch? @relation(fields:[branchId], references:[id]) createdAt DateTime @default(now()) }
model Branch { id String @id @default(cuid()) code String @unique name String address String? users User[] inventories Inventory[] sales Sale[] expenses Expense[] transfersOut Transfer[] @relation("fromBranch") transfersIn Transfer[] @relation("toBranch") createdAt DateTime @default(now()) }
model Product { id String @id @default(cuid()) sku String @unique name String category String unitPrice Decimal @db.Decimal(10,2) costPrice Decimal @db.Decimal(10,2) inventories Inventory[] saleItems SaleItem[] transferItems TransferItem[] createdAt DateTime @default(now()) updatedAt DateTime @updatedAt }
model Inventory { id String @id @default(cuid()) branchId String productId String quantity Int @default(0) minStock Int @default(10) branch Branch @relation(fields:[branchId], references:[id]) product Product @relation(fields:[productId], references:[id]) @@unique([branchId, productId]) }
model Sale { id String @id @default(cuid()) invoiceNo String @unique branchId String customerName String? customerPhone String? paymentStatus PaymentStatus @default(PAID) paidAmount Decimal @db.Decimal(10,2) creditAmount Decimal @db.Decimal(10,2) totalAmount Decimal @db.Decimal(10,2) branch Branch @relation(fields:[branchId], references:[id]) items SaleItem[] createdById String? createdAt DateTime @default(now()) }
model SaleItem { id String @id @default(cuid()) saleId String productId String quantity Int unitPrice Decimal @db.Decimal(10,2) lineTotal Decimal @db.Decimal(10,2) sale Sale @relation(fields:[saleId], references:[id], onDelete:Cascade) product Product @relation(fields:[productId], references:[id]) }
model Expense { id String @id @default(cuid()) branchId String category String description String amount Decimal @db.Decimal(10,2) branch Branch @relation(fields:[branchId], references:[id]) createdAt DateTime @default(now()) }
model Transfer { id String @id @default(cuid()) fromBranchId String toBranchId String status TransferStatus @default(COMPLETED) note String? fromBranch Branch @relation("fromBranch", fields:[fromBranchId], references:[id]) toBranch Branch @relation("toBranch", fields:[toBranchId], references:[id]) items TransferItem[] createdAt DateTime @default(now()) }
model TransferItem { id String @id @default(cuid()) transferId String productId String quantity Int transfer Transfer @relation(fields:[transferId], references:[id], onDelete:Cascade) product Product @relation(fields:[productId], references:[id]) }
''',
"backend/prisma/seed.js": r'''import { PrismaClient } from '@prisma/client';
import bcrypt from 'bcryptjs';
const prisma = new PrismaClient();
const pass = await bcrypt.hash('Admin123!', 10);
const managerPass = await bcrypt.hash('Manager123!', 10);
const branches = await Promise.all(['A','B','C'].map(code => prisma.branch.upsert({ where:{code}, update:{}, create:{code, name:`Branch ${code}`, address:`Shop ${code} Main Market`} })));
const products = await Promise.all([
 ['WIRE-1.5','Copper Wire 1.5mm','Wires',25,18],['LED-9W','LED Bulb 9W','Lighting',99,65],['MCB-32A','MCB 32 Amp','Switchgear',450,320],['SW-6A','Modular Switch 6A','Switches',80,45]
].map(([sku,name,category,unitPrice,costPrice])=>prisma.product.upsert({where:{sku},update:{},create:{sku,name,category,unitPrice,costPrice}})));
for (const b of branches) for (const p of products) await prisma.inventory.upsert({where:{branchId_productId:{branchId:b.id,productId:p.id}},update:{},create:{branchId:b.id,productId:p.id,quantity:30,minStock:10}});
await prisma.user.upsert({where:{email:'admin@shops.local'},update:{},create:{email:'admin@shops.local',passwordHash:pass,name:'Owner Admin',role:'ADMIN'}});
for (const b of branches) await prisma.user.upsert({where:{email:`manager.${b.code.toLowerCase()}@shops.local`},update:{},create:{email:`manager.${b.code.toLowerCase()}@shops.local`,passwordHash:managerPass,name:`Manager ${b.code}`,role:'MANAGER',branchId:b.id}});
await prisma.$disconnect();
''',
"backend/src/server.js": r'''import 'dotenv/config';
import express from 'express';
import cors from 'cors';
import helmet from 'helmet';
import rateLimit from 'express-rate-limit';
import { PrismaClient } from '@prisma/client';
import bcrypt from 'bcryptjs';
import jwt from 'jsonwebtoken';
import cron from 'node-cron';
import twilio from 'twilio';
import nodemailer from 'nodemailer';
import dayjs from 'dayjs';

export const prisma = new PrismaClient();
const app = express();
app.use(helmet()); app.use(cors({origin:true,credentials:true})); app.use(express.json()); app.use(rateLimit({windowMs:60000, max:300}));
const sign = u => jwt.sign({id:u.id, role:u.role, branchId:u.branchId}, process.env.JWT_SECRET, {expiresIn:'12h'});
const auth = async (req,res,next)=>{ try{ const token=(req.headers.authorization||'').replace('Bearer ',''); const payload=jwt.verify(token,process.env.JWT_SECRET); req.user=payload; next(); }catch{ res.status(401).json({error:'Unauthorized'}); } };
const requireAdmin = (req,res,next)=> req.user.role==='ADMIN'?next():res.status(403).json({error:'Admin only'});
const branchScope = req => req.user.role === 'ADMIN' ? {} : { branchId: req.user.branchId };

app.post('/api/auth/login', async (req,res)=>{ const {email,password}=req.body; const user=await prisma.user.findUnique({where:{email},include:{branch:true}}); if(!user || !(await bcrypt.compare(password,user.passwordHash))) return res.status(401).json({error:'Invalid credentials'}); res.json({token:sign(user), user:{id:user.id,email:user.email,name:user.name,role:user.role,branch:user.branch}}); });
app.get('/api/branches', auth, async (req,res)=> res.json(await prisma.branch.findMany({orderBy:{code:'asc'}})));
app.get('/api/dashboard', auth, async (req,res)=>{ const start=dayjs().startOf('day').toDate(); const scope=branchScope(req); const [sales, expenses, lowStock, pendingCredit]=await Promise.all([
 prisma.sale.aggregate({where:{...scope,createdAt:{gte:start}},_sum:{totalAmount:true},_count:true}),
 prisma.expense.aggregate({where:{...scope,createdAt:{gte:start}},_sum:{amount:true}}),
 prisma.inventory.findMany({where:{...(scope.branchId?{branchId:scope.branchId}:{}), quantity:{lte: Number(process.env.LOW_STOCK_THRESHOLD||10)}},include:{product:true,branch:true},take:10}),
 prisma.sale.aggregate({where:{...scope,creditAmount:{gt:0}},_sum:{creditAmount:true}})
 ]); res.json({revenue:sales._sum.totalAmount||0,saleCount:sales._count,expenses:expenses._sum.amount||0,pendingCredit:pendingCredit._sum.creditAmount||0,lowStock}); });
app.get('/api/inventory', auth, async (req,res)=> res.json(await prisma.inventory.findMany({where:branchScope(req),include:{product:true,branch:true},orderBy:{branch:{code:'asc'}}})));
app.post('/api/sales', auth, async (req,res)=>{ const {branchId,customerName,customerPhone,paymentStatus='PAID',paidAmount=0,items}=req.body; const effectiveBranch=req.user.role==='ADMIN'?branchId:req.user.branchId; const result=await prisma.$transaction(async tx=>{ let total=0; for(const i of items){ const inv=await tx.inventory.findUnique({where:{branchId_productId:{branchId:effectiveBranch,productId:i.productId}}}); if(!inv||inv.quantity<i.quantity) throw new Error('Insufficient stock'); total += Number(i.unitPrice)*i.quantity; }
 const sale=await tx.sale.create({data:{invoiceNo:`INV-${Date.now()}`,branchId:effectiveBranch,customerName,customerPhone,paymentStatus,paidAmount,creditAmount:Math.max(total-Number(paidAmount),0),totalAmount:total,createdById:req.user.id,items:{create:items.map(i=>({productId:i.productId,quantity:i.quantity,unitPrice:i.unitPrice,lineTotal:Number(i.unitPrice)*i.quantity}))}},include:{items:true}});
 for(const i of items) await tx.inventory.update({where:{branchId_productId:{branchId:effectiveBranch,productId:i.productId}},data:{quantity:{decrement:i.quantity}}}); return sale; }); res.status(201).json(result); });
app.post('/api/expenses', auth, async (req,res)=>{ const branchId=req.user.role==='ADMIN'?req.body.branchId:req.user.branchId; res.status(201).json(await prisma.expense.create({data:{branchId,category:req.body.category,description:req.body.description,amount:req.body.amount}})); });
app.post('/api/transfers', auth, requireAdmin, async (req,res)=>{ const {fromBranchId,toBranchId,items,note}=req.body; const t=await prisma.$transaction(async tx=>{ for(const i of items){ await tx.inventory.update({where:{branchId_productId:{branchId:fromBranchId,productId:i.productId}},data:{quantity:{decrement:i.quantity}}}); await tx.inventory.upsert({where:{branchId_productId:{branchId:toBranchId,productId:i.productId}},update:{quantity:{increment:i.quantity}},create:{branchId:toBranchId,productId:i.productId,quantity:i.quantity}}); } return tx.transfer.create({data:{fromBranchId,toBranchId,note,items:{create:items}},include:{items:true}}); }); res.status(201).json(t); });

async function buildDailyReport(){ const start=dayjs().startOf('day').toDate(); const [revenue, top, low, credit]=await Promise.all([
 prisma.sale.aggregate({where:{createdAt:{gte:start}},_sum:{totalAmount:true}}),
 prisma.saleItem.groupBy({by:['productId'],where:{sale:{createdAt:{gte:start}}},_sum:{quantity:true},orderBy:{_sum:{quantity:'desc'}},take:3}),
 prisma.inventory.findMany({where:{quantity:{lte:Number(process.env.LOW_STOCK_THRESHOLD||10)}},include:{product:true,branch:true}}),
 prisma.sale.aggregate({where:{creditAmount:{gt:0}},_sum:{creditAmount:true}})
 ]); const products=await prisma.product.findMany({where:{id:{in:top.map(t=>t.productId)}}}); const rows=top.map(t=>({name:products.find(p=>p.id===t.productId)?.name||t.productId, qty:t._sum.quantity||0}));
 const text=`Daily Electrical Shops Report\nRevenue: ₹${revenue._sum.totalAmount||0}\nTop Items: ${rows.map(r=>`${r.name} (${r.qty})`).join(', ')||'None'}\nLow Stock: ${low.length}\nPending Credit: ₹${credit._sum.creditAmount||0}`;
 const html=`<div style="font-family:-apple-system,BlinkMacSystemFont,'SF Pro Display',Arial;background:#f5f5f7;padding:32px"><div style="background:white;border-radius:18px;padding:24px;box-shadow:0 12px 30px rgba(0,0,0,.08)"><h1>Daily Report</h1><p><b>Total Revenue:</b> ₹${revenue._sum.totalAmount||0}</p><p><b>Pending Credit:</b> ₹${credit._sum.creditAmount||0}</p><h2>Top 3 Selling Items</h2><table width="100%" cellpadding="10"><tr><th align="left">Item</th><th align="right">Qty</th></tr>${rows.map(r=>`<tr><td>${r.name}</td><td align="right">${r.qty}</td></tr>`).join('')}</table><h2>Low Stock Alerts</h2><table width="100%" cellpadding="10"><tr><th align="left">Branch</th><th align="left">Product</th><th align="right">Qty</th></tr>${low.map(i=>`<tr><td>${i.branch.code}</td><td>${i.product.name}</td><td align="right">${i.quantity}</td></tr>`).join('')}</table></div></div>`;
 return {text,html}; }
async function sendDailyReport(){ const {text,html}=await buildDailyReport(); if(process.env.TWILIO_ACCOUNT_SID) await twilio(process.env.TWILIO_ACCOUNT_SID,process.env.TWILIO_AUTH_TOKEN).messages.create({from:process.env.TWILIO_WHATSAPP_FROM,to:process.env.REPORT_WHATSAPP_TO,body:text}); if(process.env.SMTP_HOST) await nodemailer.createTransport({host:process.env.SMTP_HOST,port:Number(process.env.SMTP_PORT||587),secure:process.env.SMTP_SECURE==='true',auth:{user:process.env.SMTP_USER,pass:process.env.SMTP_PASS}}).sendMail({from:process.env.REPORT_EMAIL_FROM,to:process.env.REPORT_EMAIL_TO,subject:'9 PM Electrical Shops Daily Report',html,text}); return {text}; }
cron.schedule('0 21 * * *', sendDailyReport, {timezone:process.env.REPORT_TIMEZONE||'UTC'});
app.post('/api/reports/daily/send', auth, requireAdmin, async (req,res)=>res.json(await sendDailyReport()));
app.listen(process.env.PORT||4000,()=>console.log(`API running on ${process.env.PORT||4000}`));
''',
"frontend/Dockerfile": r'''FROM node:20-alpine
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
''',
"frontend/package.json": r'''{"scripts":{"dev":"vite --host 0.0.0.0","build":"vite build","preview":"vite preview"},"dependencies":{"@vitejs/plugin-react":"latest","vite":"latest","react":"latest","react-dom":"latest","lucide-react":"^0.468.0"},"devDependencies":{"tailwindcss":"^3.4.14","postcss":"^8.4.49","autoprefixer":"^10.4.20"},"type":"module"}
''',
"frontend/index.html": r'''<div id="root"></div><script type="module" src="/src/main.jsx"></script>
''',
"frontend/tailwind.config.js": r'''export default {content:['./index.html','./src/**/*.{js,jsx}'],darkMode:'class',theme:{extend:{fontFamily:{sans:['-apple-system','BlinkMacSystemFont','SF Pro Display','Inter','sans-serif']},borderRadius:{apple:'16px'},boxShadow:{apple:'0 18px 50px rgba(0,0,0,0.10)'}}},plugins:[]}
''',
"frontend/postcss.config.js": r'''export default {plugins:{tailwindcss:{},autoprefixer:{}}}
''',
"frontend/src/main.jsx": r'''import React,{useEffect,useMemo,useState}from'react';import{createRoot}from'react-dom/client';import{LayoutDashboard,Package,Receipt,SunMoon}from'lucide-react';import'./style.css';
const API='http://localhost:4000/api';
function App(){const[token,setToken]=useState(localStorage.token||'');const[user,setUser]=useState(JSON.parse(localStorage.user||'null'));const[page,setPage]=useState('Dashboard');const[dark,setDark]=useState(localStorage.dark==='1');useEffect(()=>{document.documentElement.classList.toggle('dark',dark);localStorage.dark=dark?'1':'0'},[dark]);if(!token)return <Login onLogin={(t,u)=>{localStorage.token=t;localStorage.user=JSON.stringify(u);setToken(t);setUser(u)}}/>;return <div className="min-h-screen bg-apple text-zinc-950 dark:bg-black dark:text-white"><aside className="fixed left-4 top-4 bottom-4 w-64 glass rounded-[24px] p-5"><h1 className="text-2xl font-black">ElectricOS</h1><p className="text-sm text-zinc-500 mb-8">{user?.role} {user?.branch?.code||'All branches'}</p>{[['Dashboard',LayoutDashboard],['Inventory',Package],['Sales',Receipt]].map(([n,Icon])=><button key={n} onClick={()=>setPage(n)} className={`nav ${page===n?'active':''}`}><Icon size={18}/>{n}</button>)}<button onClick={()=>setDark(!dark)} className="nav mt-8"><SunMoon size={18}/>Dark Mode</button></aside><main className="ml-72 p-8">{page==='Dashboard'?<Dashboard token={token}/>:page==='Inventory'?<Inventory token={token}/>:<Sales token={token} user={user}/>}</main></div>}
function Login({onLogin}){const[email,setEmail]=useState('admin@shops.local'),[password,setPassword]=useState('Admin123!'),[err,setErr]=useState('');async function submit(e){e.preventDefault();const r=await fetch(`${API}/auth/login`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email,password})});const d=await r.json();if(!r.ok)setErr(d.error);else onLogin(d.token,d.user)}return <div className="min-h-screen grid place-items-center bg-apple"><form onSubmit={submit} className="card w-[420px]"><h1 className="text-4xl font-black mb-2">Welcome back</h1><p className="text-zinc-500 mb-6">Manage all three shops beautifully.</p><input className="input" value={email} onChange={e=>setEmail(e.target.value)}/><input className="input" type="password" value={password} onChange={e=>setPassword(e.target.value)}/>{err&&<p className="text-red-500">{err}</p>}<button className="primary">Sign in</button></form></div>}
function useApi(path,token){const[data,setData]=useState(null);useEffect(()=>{fetch(API+path,{headers:{Authorization:`Bearer ${token}`}}).then(r=>r.json()).then(setData)},[path,token]);return data}
function Dashboard({token}){const d=useApi('/dashboard',token);return <><Title>Live Dashboard</Title><div className="grid-cards"><Stat label="Today's Revenue" value={`₹${d?.revenue||0}`}/><Stat label="Sales" value={d?.saleCount||0}/><Stat label="Expenses" value={`₹${d?.expenses||0}`}/><Stat label="Pending Credit" value={`₹${d?.pendingCredit||0}`}/></div><section className="card mt-6"><h2 className="text-2xl font-bold mb-4">Low Stock Alerts</h2>{d?.lowStock?.map(i=><div className="row" key={i.id}><span>{i.branch.code} · {i.product.name}</span><b>{i.quantity}</b></div>)}</section></>}
function Inventory({token}){const inv=useApi('/inventory',token);return <><Title>Inventory Grid</Title><div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">{inv?.map(i=><div className="card" key={i.id}><p className="text-sm text-zinc-500">Branch {i.branch.code} · {i.product.category}</p><h2 className="text-2xl font-black">{i.product.name}</h2><p className="text-5xl font-black my-4">{i.quantity}</p><p>SKU {i.product.sku} · ₹{i.product.unitPrice}</p></div>)}</div></>}
function Sales({token,user}){const inv=useApi('/inventory',token);const[productId,setProductId]=useState(''),[quantity,setQuantity]=useState(1),[paid,setPaid]=useState(0);const product=useMemo(()=>inv?.find(i=>i.productId===productId)?.product,[inv,productId]);async function submit(e){e.preventDefault();await fetch(`${API}/sales`,{method:'POST',headers:{'Content-Type':'application/json',Authorization:`Bearer ${token}`},body:JSON.stringify({branchId:user?.branch?.id,paidAmount:paid,paymentStatus:Number(paid)>=(product?.unitPrice||0)*quantity?'PAID':'CREDIT',items:[{productId,quantity:Number(quantity),unitPrice:product?.unitPrice||0}]})});alert('Sale recorded');location.reload()}return <><Title>Sales Entry</Title><form onSubmit={submit} className="card max-w-2xl"><select className="input" onChange={e=>setProductId(e.target.value)}><option>Select product</option>{inv?.map(i=><option value={i.productId} key={i.id}>{i.branch.code} · {i.product.name} ({i.quantity})</option>)}</select><input className="input" type="number" min="1" value={quantity} onChange={e=>setQuantity(e.target.value)}/><input className="input" type="number" placeholder="Paid amount" value={paid} onChange={e=>setPaid(e.target.value)}/><button className="primary">Record Sale</button></form></>}
const Title=({children})=><h1 className="text-5xl font-black tracking-tight mb-8">{children}</h1>;const Stat=({label,value})=><div className="card"><p className="text-zinc-500">{label}</p><h2 className="text-4xl font-black mt-3">{value}</h2></div>;
createRoot(document.getElementById('root')).render(<App/>);
''',
"frontend/src/style.css": r'''@tailwind base;@tailwind components;@tailwind utilities;body{font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display",Inter,sans-serif}.bg-apple{background:#f5f5f7}.glass{background:rgba(255,255,255,.68);backdrop-filter:blur(20px);box-shadow:0 18px 50px rgba(0,0,0,.1);border:1px solid rgba(255,255,255,.5)}.dark .glass{background:rgba(28,28,30,.72);border-color:rgba(255,255,255,.08)}.card{@apply rounded-[16px] bg-white p-6 shadow-apple dark:bg-zinc-900 dark:shadow-none}.nav{@apply mb-2 flex w-full items-center gap-3 rounded-[16px] px-4 py-3 text-left font-semibold text-zinc-600 transition hover:bg-white/70 dark:text-zinc-300 dark:hover:bg-white/10}.nav.active{@apply bg-black text-white dark:bg-white dark:text-black}.grid-cards{@apply grid gap-5 md:grid-cols-2 xl:grid-cols-4}.input{@apply mb-4 w-full rounded-[16px] border border-zinc-200 bg-white px-4 py-3 outline-none focus:ring-4 focus:ring-blue-500/20 dark:border-zinc-700 dark:bg-zinc-950}.primary{@apply w-full rounded-[16px] bg-black px-5 py-3 font-bold text-white transition hover:scale-[1.01] dark:bg-white dark:text-black}.row{@apply flex items-center justify-between border-b border-zinc-100 py-3 dark:border-zinc-800}
''',
"scripts/README.md": "Utility scripts can be added here for backups, imports, and deployment automation.\n",
"docker/README.md": "Docker-related overrides and production deployment files can be placed here.\n"
}

def write_files():
    if ROOT.exists(): shutil.rmtree(ROOT)
    ROOT.mkdir(parents=True)
    for rel, content in files.items():
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')

def zip_project():
    if ZIP_PATH.exists(): ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, 'w', zipfile.ZIP_DEFLATED) as zf:
        for path in ROOT.rglob('*'):
            zf.write(path, path.relative_to(ROOT.parent))

if __name__ == '__main__':
    DESKTOP.mkdir(parents=True, exist_ok=True)
    write_files(); zip_project()
    print(f"Success! Created {ROOT} and {ZIP_PATH}.")
    print("Unzip electrical-shop-system.zip and run: docker-compose up --build")
