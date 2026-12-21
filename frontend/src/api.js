// 所有页面共用同一个请求函数：统一处理 JSON 和错误信息。
export async function request(url, method = "GET", body = null) {
  const isFile = body instanceof Blob;
  const headers = body === null ? {} : { "Content-Type": isFile ? "text/csv" : "application/json" };
  let response;
  try {
    response = await fetch(url, {
      method,
      body: body ?? undefined,
      headers,
      cache: "no-store",
    });
  } catch {
    throw new Error("无法连接服务器，请确认后端服务已启动");
  }

  const text = await response.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = null;
    }
  }
  if (!response.ok) {
    throw new Error(data?.detail || "请求失败，请稍后重试");
  }
  return data;
}
