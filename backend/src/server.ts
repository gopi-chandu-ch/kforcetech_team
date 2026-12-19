import 'dotenv/config'
import express from 'express'
import cors from 'cors'
import helmet from 'helmet'
import rateLimit from 'express-rate-limit'
import path from 'path'
import { fileURLToPath } from 'url'
import { config } from './config.js'
import { ensureStorage } from './storage/init.js'
import employeesRouter from './routes/employees.js'
import healthRouter from './routes/health.js'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
await ensureStorage()

const app = express()
app.use(helmet())
app.use(cors({ origin: config.clientOrigin, credentials: true }))
app.use(express.json({ limit: '1mb' }))
app.use(rateLimit({ windowMs: 15 * 60 * 1000, max: 300 }))
app.use('/api/health', healthRouter)
app.use('/api/employees', employeesRouter)

app.get('/api', (_req, res) => res.json({ name: 'KforceTech ATS API', status: 'ok' }))

app.listen(config.port, config.host, () => {
  console.log(`KforceTech ATS API listening on http://${config.host}:${config.port}`)
})
