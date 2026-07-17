/**
 * 前后端接口集成测试
 * 运行前请确保后端已启动：http://127.0.0.1:8780
 *
 * 用法：node scripts/integration-test.mjs
 */

const BASE = process.env.API_BASE || 'http://127.0.0.1:8780'

const results = []

function check(name, ok, detail = '') {
  results.push({ name, ok, detail })
  console.log(`[${ok ? 'PASS' : 'FAIL'}] ${name}${detail ? ` - ${detail}` : ''}`)
}

async function request(method, path, { body, formData } = {}) {
  const url = `${BASE}${path}`
  const opts = { method }
  if (formData) {
    opts.body = formData
  } else if (body != null) {
    opts.headers = { 'Content-Type': 'application/json' }
    opts.body = JSON.stringify(body)
  }
  const res = await fetch(url, opts)
  let data = null
  const text = await res.text()
  try {
    data = text ? JSON.parse(text) : null
  } catch {
    data = text
  }
  return { status: res.status, data }
}

async function main() {
  console.log(`\n=== GraphRAG 前后端集成测试 ===`)
  console.log(`API Base: ${BASE}\n`)

  // 1. Health
  let r = await request('GET', '/api/v1/health')
  check('GET /api/v1/health', r.status === 200, `status=${r.data?.status}`)

  // 2. Documents list
  r = await request('GET', '/api/v1/documents')
  check('GET /api/v1/documents', r.status === 200, `total=${r.data?.total}`)
  const indexed = (r.data?.items || []).find((d) => d.status === 'indexed')

  // 3. Upload validation
  const badForm = new FormData()
  badForm.append('file', new Blob(['x']), 'test.exe')
  r = await request('POST', '/api/v1/documents', { formData: badForm })
  check('POST /api/v1/documents (UNSUPPORTED_FORMAT)', r.status === 400 && r.data?.error?.code === 'UNSUPPORTED_FORMAT')

  // 4. Document 404
  r = await request('GET', '/api/v1/documents/doc_notexist')
  check('GET /api/v1/documents/{id} 404', r.status === 404)

  // 5. Job 404
  r = await request('GET', '/api/v1/index/jobs/notexist1234')
  check('GET /api/v1/index/jobs/{id} 404', r.status === 404)

  if (indexed) {
    const docId = indexed.document_id
    const endpoints = [
      ['GET', `/api/v1/documents/${docId}`, null],
      ['GET', `/api/v1/documents/${docId}/kg/nodes`, null],
      ['GET', `/api/v1/documents/${docId}/kg/edges`, null],
      ['GET', `/api/v1/documents/${docId}/extractions`, null],
      ['GET', `/api/v1/documents/${docId}/blocks`, null],
      ['GET', `/api/v1/documents/${docId}/content/markdown?source=mineru`, null],
    ]

    for (const [method, path] of endpoints) {
      r = await request(method, path)
      check(`${method} ${path.replace(docId, '{id}')}`, r.status === 200)
    }

    r = await fetch(`${BASE}/api/v1/documents/${docId}/file`)
    check('GET /api/v1/documents/{id}/file', r.status === 200, `content-type=${r.headers.get('content-type')}`)

    if (indexed.latest_job_id) {
      const jobId = indexed.latest_job_id
      r = await request('GET', `/api/v1/index/jobs/${jobId}`)
      check('GET /api/v1/index/jobs/{id}', r.status === 200, `status=${r.data?.status}`)

      r = await request('GET', `/api/v1/index/jobs/${jobId}/result`)
      check('GET /api/v1/index/jobs/{id}/result', r.status === 200)
    }

    r = await request('POST', '/api/v1/query', {
      body: {
        document_id: docId,
        question: 'GraphRAG 使用了什么文档解析组件？',
        options: { include_trace: true },
      },
    })
    check('POST /api/v1/query', r.status === 200 && r.data?.answer, `citations=${r.data?.citations?.length ?? 0}`)
  } else {
    check('Indexed document APIs', true, 'skip - no indexed document in storage')
    check('POST /api/v1/query', true, 'skip - no indexed document')
  }

  // 未开发接口：仅验证不存在
  for (const [name, path, body] of [
    ['POST /api/v1/query/stream (应未实现)', '/api/v1/query/stream', { document_id: 'doc_x', question: 'test' }],
    ['POST /api/v1/query/sessions (应未实现)', '/api/v1/query/sessions', { document_id: 'doc_x' }],
  ]) {
    r = await request('POST', path, { body })
    check(name, r.status === 404 || r.status === 405 || r.status === 422, `status=${r.status}`)
  }

  const failed = results.filter((x) => !x.ok)
  console.log(`\n--- Summary: ${results.length - failed.length}/${results.length} passed ---`)
  if (failed.length) {
    console.log('Failed:', failed.map((f) => f.name).join(', '))
    process.exit(1)
  }
}

main().catch((err) => {
  console.error('Integration test error:', err.message)
  process.exit(1)
})
