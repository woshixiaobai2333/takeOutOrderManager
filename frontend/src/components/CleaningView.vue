<script setup>
import { computed, onMounted, ref } from "vue";
import { request } from "../api";

const emit = defineEmits(["notify", "imported"]);

const report = ref(null);
const fileInput = ref(null);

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

async function upload() {
  try {
    report.value = await request("/api/import", "POST", fileInput.value.files[0]);
    emit("imported");
  } catch (error) {
    emit("notify", error.message);
  }
}

onMounted(async () => {
  try {
    const data = await request("/api/report");
    if (data) report.value = data;
  } catch {
    emit("notify", "无法读取清洗报告");
  }
});
</script>

<template>
  <section id="cleaning">
    <header>
      <div>
        <h1>数据清洗与导入</h1>
        <p>只追加合格的新订单，保留数据库中已有的订单。</p>
      </div>
      <a class="button" href="/api/sample">下载示例 CSV</a>
    </header>

    <article>
      <h2>导入订单</h2>
      <p>选择 UTF-8 编码的 CSV，表头须与示例一致。系统会检查必填项、单价、份数、分类、时间、状态和重复订单号。</p>
      <form id="upload" class="actions" @submit.prevent="upload">
        <input
          ref="fileInput"
          id="file"
          type="file"
          accept=".csv"
          required
          aria-label="订单 CSV 文件"
        >
        <button class="primary">清洗并导入</button>
      </form>
    </article>

    <article>
      <div class="row">
        <h2>最近一次清洗报告</h2>
        <a
          id="download"
          href="/api/report"
          :hidden="!report || !!report.warning"
        >下载 JSON</a>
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
