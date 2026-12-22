<script setup>
import { onMounted, ref } from "vue";
import { request } from "../api";
import UiIcon from "./UiIcon.vue";

const emit = defineEmits(["notify", "imported"]);

const report = ref(null);
const reportLoading = ref(true);
const reportFailed = ref(false);
const file = ref(null);
const dragging = ref(false);
const importing = ref(false);

// 拖放和系统文件选择器共用一条路径。用户确认前文件只保存在当前页面。
function chooseFile(files) {
  dragging.value = false;
  if (importing.value || !files.length) return;
  if (files.length !== 1 || !files[0].name.toLowerCase().endsWith(".csv")) {
    file.value = null;
    emit("notify", "请选择一个 CSV 文件");
    return;
  }
  file.value = files[0];
}

async function upload() {
  if (!file.value || importing.value) return;
  importing.value = true;
  try {
    report.value = await request("/api/import", "POST", file.value);
    emit("notify", `清洗完成，已导入 ${report.value.after} 笔，剔除 ${report.value.errors.length} 笔`, "success");
    emit("imported");
  } catch (error) {
    emit("notify", error.message);
  } finally {
    importing.value = false;
  }
}

async function loadReport() {
  reportLoading.value = true;
  reportFailed.value = false;
  try {
    const data = await request("/api/report");
    if (data && !report.value) report.value = data;
  } catch {
    reportFailed.value = true;
  } finally {
    reportLoading.value = false;
  }
}

onMounted(loadReport);
</script>

<template>
  <section id="cleaning">
    <header>
      <h1>数据清洗与导入</h1>
      <a class="button" href="/api/sample"><UiIcon name="download" />下载示例 CSV</a>
    </header>

    <div class="split">
      <article class="panel import">
        <h2>导入订单</h2>
        <p>使用 UTF-8 编码，表头须与示例一致。只追加合格的新订单。</p>
        <form id="upload" @submit.prevent="upload">
          <label
            class="dropzone" :class="{ dragging }"
            @dragover.prevent="dragging = true"
            @dragleave="dragging = false"
            @drop.prevent="chooseFile($event.dataTransfer.files)"
          >
            <input
              id="file" class="visually-hidden" type="file" accept=".csv"
              :disabled="importing" aria-label="订单 CSV 文件"
              @change="chooseFile($event.target.files)"
            >
            <UiIcon name="upload" width="27" height="27" />
            <span v-if="file">
              {{ file.name }}
              <small>{{ (file.size / 1024).toFixed(1) }} KB · 点击更换</small>
            </span>
            <span v-else>选择 CSV 文件 <small>或将文件拖到这里</small></span>
          </label>
          <button class="primary" :disabled="!file || importing">
            {{ importing ? "导入中…" : "清洗并导入" }}
          </button>
        </form>
        <details>
          <summary>清洗规则 <UiIcon name="down" /></summary>
          <p>检查必填项、单价、份数、分类、时间和状态。订单号重复时保留已有订单。</p>
        </details>
      </article>

      <article class="panel report">
        <div class="row">
          <h2>最近一次清洗报告</h2>
          <a v-if="report && !report.warning" id="download" href="/api/report" download>
            <UiIcon name="download" /> 下载 JSON
          </a>
        </div>
        <template v-if="report">
          <p v-if="report.time">{{ report.time }}</p>
          <p v-if="report.warning" class="warning" role="alert">{{ report.warning }}</p>
          <dl id="summary" aria-live="polite">
            <div><dt>原始记录</dt><dd>{{ report.before }}</dd></div>
            <div><dt>成功导入</dt><dd>{{ report.after }}</dd></div>
            <div><dt>剔除记录</dt><dd>{{ report.errors.length }}</dd></div>
          </dl>
          <details v-if="report.errors.length" :key="report.time">
            <summary>查看剔除原因 <UiIcon name="down" /></summary>
            <table id="report">
              <thead>
                <tr><th>CSV 行号</th><th>剔除原因</th></tr>
              </thead>
              <tbody id="errors">
                <tr v-for="error in report.errors" :key="error.line">
                  <td>{{ error.line }}</td>
                  <td>{{ error.reason }}</td>
                </tr>
              </tbody>
            </table>
          </details>
          <p v-else>所有记录均已导入。</p>
        </template>
        <div v-else class="empty" role="status">
          <template v-if="reportLoading">正在读取报告…</template>
          <template v-else-if="reportFailed">
            无法读取清洗报告
            <button class="text-button" @click="loadReport">重试</button>
          </template>
          <template v-else>
            <UiIcon name="cleaning" width="36" height="36" />
            <strong>暂无清洗报告</strong>
            <p>导入后可查看结果和剔除原因。</p>
          </template>
        </div>
      </article>
    </div>
  </section>
</template>

<style scoped>
.split {
  margin-top: 0;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  align-items: start;
}

.panel {
  padding: var(--inset);
}

p {
  margin-top: 8px;
  overflow-wrap: anywhere;
}

#upload {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  margin-block: 24px 18px;
  gap: 20px;
}

.dropzone {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 14px;
  background: var(--subtle);
  border: 1px dashed #b4c3de;
  border-radius: 10px;
  padding: 32px 16px;
  color: var(--link);
  cursor: pointer;
  transition: background-color 150ms, border-color 150ms;
}

.dropzone > * {
  pointer-events: none;
  overflow-wrap: anywhere;
  max-width: 100%;
  text-align: center;
}

.dropzone small {
  display: block;
  margin-top: 5px;
}

.dropzone:hover, .dropzone:focus-within, .dragging {
  background: #edf2fe;
  border-color: var(--primary);
}

.dropzone:focus-within {
  outline: 2px solid var(--primary);
  outline-offset: 2px;
}

summary {
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: 40px;
  color: var(--link);
}

summary::-webkit-details-marker {
  display: none;
}

details[open] summary svg {
  transform: rotate(180deg);
}

.empty {
  padding-block: 68px;
}

.empty svg {
  color: #98a9c7;
  stroke-width: 1.5;
}

.empty strong {
  display: block;
  margin-top: 18px;
  font-size: 16px;
  color: var(--ink);
  font-weight: 500;
}

.warning {
  color: var(--danger);
}

#summary {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  border-block: var(--line);
  padding-block: 22px;
  margin: 24px 0 16px;
  color: var(--muted);
}

dd {
  margin: 6px 0 0;
  font-size: 24px;
  font-weight: 600;
  color: var(--ink);
}

#report {
  margin-top: 12px;
  white-space: normal;
  overflow-wrap: anywhere;
}

#report th:first-child {
  width: 104px;
}

@media (max-width: 820px) {
  .split {
    grid-template-columns: minmax(0, 1fr);
  }

  .empty {
    padding-block: 36px;
  }
}

@media (max-width: 460px) {
  #report th:first-child {
    width: 84px;
  }

  #summary, #download {
    font-size: 13px;
  }
}
</style>
