<script setup>
import { computed, onMounted, ref } from "vue";
import { request } from "../api";
import UiIcon from "./UiIcon.vue";

const emit = defineEmits(["notify", "imported"]);

const report = ref(null);
const file = ref(null);
const dragging = ref(false);
const importing = ref(false);

const summaryText = computed(() => {
  const current = report.value;
  if (!current) {
    return "导入后，这里会显示清洗前后的笔数，以及每条异常记录的行号和原因。";
  }
  let text = `原始 ${current.before} 笔，成功导入 ${current.after} 笔，剔除 ${current.errors.length} 笔。`;
  if (current.time) text += "  " + current.time;
  if (current.warning) text += "  " + current.warning;
  return text;
});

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

onMounted(async () => {
  try {
    const data = await request("/api/report");
    if (data && !report.value) report.value = data;
  } catch {
    emit("notify", "无法读取清洗报告");
  }
});
</script>

<template>
  <section id="cleaning">
    <header>
      <h1>数据清洗与导入</h1>
      <a class="button" href="/api/sample"><UiIcon name="download" />下载示例 CSV</a>
    </header>

    <article class="import">
      <h2>导入订单</h2>
      <p>选择 UTF-8 编码的 CSV 文件，表头须与示例一致。只追加合格的新订单，保留已有订单。</p>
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
          <UiIcon name="upload" width="22" height="22" />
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
      <small>检查项目包括必填项、单价、份数、分类、时间、状态和重复订单号。</small>
    </article>

    <article>
      <div class="row">
        <h2>最近一次清洗报告</h2>
        <a
          id="download"
          href="/api/report"
          :hidden="!report || !!report.warning"
        ><UiIcon name="download" /> 下载 JSON</a>
      </div>
      <p id="summary">{{ summaryText }}</p>
      <table v-if="report?.errors?.length" id="report">
        <thead>
          <tr><th>CSV 行号</th><th>剔除原因</th></tr>
        </thead>
        <tbody id="errors">
          <tr v-for="(error, index) in report.errors" :key="index">
            <td>{{ error.line }}</td>
            <td>{{ error.reason }}</td>
          </tr>
        </tbody>
      </table>
    </article>
  </section>
</template>

<style scoped>
.import {
  border-top: var(--line);
  padding-block: 22px 32px;
}

.import p {
  margin-top: 6px;
}

#upload {
  margin: 18px 0 10px;
  display: flex;
  align-items: center;
  gap: 20px;
}

.dropzone {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 15px;
  background: var(--subtle);
  border: 1px dashed #adb2bd;
  border-radius: 7px;
  padding: 24px 16px;
  flex: 1;
  min-width: 0;
  color: var(--link);
  cursor: pointer;
  transition: background-color 150ms, border-color 150ms;
}

.dropzone > * {
  pointer-events: none;
  overflow-wrap: anywhere;
}

.dropzone small {
  display: block;
}

.dropzone:hover, .dropzone:focus-within, .dragging {
  background: #edf2fe;
  border-color: var(--primary);
}

.dropzone:focus-within {
  outline: 2px solid var(--primary);
  outline-offset: 2px;
}

.row {
  padding-bottom: 14px;
  border-bottom: var(--line);
}

#summary {
  margin-block: 16px;
  overflow-wrap: anywhere;
}

#report {
  white-space: normal;
  overflow-wrap: anywhere;
}

#report th:first-child {
  width: 120px;
}

@media (max-width: 600px) {
  #upload {
    align-items: stretch;
    flex-direction: column;
    gap: 12px;
  }

  #report th:first-child {
    width: 84px;
  }
}
</style>
