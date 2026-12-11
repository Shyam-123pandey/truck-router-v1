const configuredApiUrl = (import.meta.env.VITE_API_URL || '').trim().replace(/\/+$/, '')

function describeHtmlResponse(status, endpoint, body) {
  const looksLikeHtml = /<!doctype\\s+html|<html[\\s>]/i.test(body)
  const preview = body.replace(/\\s+/g, ' ').slice(0, 160)
  if (looksLikeHtml) {
    return new Error(
      `The API endpoint returned an HTML page (HTTP ${status}) instead of JSON. ` +
      `Check that VITE_API_URL points to your deployed Django backend and that ${endpoint} exists. ` +
      `Response preview: ${preview}`
    )
  }
  return new Error(`The API returned a non-JSON response (HTTP ${status}). ${preview}`)
}

export async function postJson(endpoint, payload) {
  const url = `${configuredApiUrl}${endpoint}`
  let response
  try {
    response = await fetch(url, {
      method: 'POST',
      headers: { Accept: 'application/json', 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    })
  } catch {
    throw new Error('Cannot reach the trip API. Verify the backend URL and that the backend service is running.')
  }

  const body = await response.text()
  let data
  try {
    data = body ? JSON.parse(body) : {}
  } catch {
    throw describeHtmlResponse(response.status, url, body)
  }

  if (!response.ok) {
    const detail = data.error || data.detail ||
      Object.entries(data).map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(', ') : value}`).join(' ')
    throw new Error(detail || `Request failed with HTTP ${response.status}`)
  }
  return data
}
