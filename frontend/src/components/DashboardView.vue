<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import Chart from "chart.js/auto";
import { money } from "../format";

const props = defineProps({
  orders: { type: Array, required: true },
  stats: { type: Object, default: null },
  analysis: { type: Object, default: null },
});

defineEmits(["new", "pending", "all"]);

const colors = ["#f39c43", "#227862", "#ccd6d1"];
const trendCanvas = ref(null);
const salesCanvas = ref(null);
const stateCanvas = ref(null);

const counts = computed(() => props.stats?.counts ?? {});
const daily = computed(() => props.stats?.daily ?? {});
const completionRate = computed(() =>
  props.orders.length
    ? Math.round((counts.value.已完成 / props.orders.length) * 100) + "%"
    : "—",
);
const period = computed(() => {
  const days = Object.keys(daily.value);
  return days.length ? days[0] + " 至 " + days[6] : "暂无订单";
});

const peakText = computed(() => {
  const data = props.analysis;
  if (!data) return "";
  if (!data.peaks.length) return "暂无已完成订单";
  const prefix = data.peaks.length > 1 ? "各 " : "";
  return `下单高峰 ${data.peaks.join("、")} · ${prefix}${data.peak_count} 笔`;
});

const analysisInfo = computed(() => {
  const data = props.analysis;
  if (!data) return "";
  const { summary } = data;
  return summary.count
    ? `已完成 ${summary.count} 笔，共售出 ${summary.quantity} 份。各榜最多显示 ${data.limit} 项。`
    : "订单完成后，这里会按消费金额和售出份数分别排名。";
});

function drawChart(canvas, type, labels, values, style, options = {}) {
  Chart.getChart(canvas)?.destroy();
  return new Chart(canvas, {
    type,
    data: { labels, datasets: [{ data: values, ...style }] },
    options: {
      maintainAspectRatio: false,
      animation: false,
      plugins: { legend: { display: false } },
      ...options,
    },
  });
}

function drawCharts() {
  if (
    !props.stats ||
    !trendCanvas.value ||
    !salesCanvas.value ||
    !stateCanvas.value
  ) {
    return;
  }

  const { counts, sales, daily } = props.stats;
  const days = Object.keys(daily);
  const axis = {
    beginAtZero: true,
    border: { display: false },
    grid: { color: "#edf0ed" },
    ticks: { precision: 0 },
  };
  const labels = { grid: { display: false }, border: { display: false } };

  drawChart(
    trendCanvas.value,
    "line",
    days.map((day) => day.slice(5)),
    Object.values(daily),
    {
      borderColor: "#f16a32",
      backgroundColor: "#f16a3218",
      pointBackgroundColor: "white",
      pointRadius: 4,
      pointHoverRadius: 6,
      tension: 0.32,
      fill: true,
    },
    { scales: { y: axis, x: labels } },
  );
  drawChart(
    salesCanvas.value,
    "bar",
    Object.keys(sales),
    Object.values(sales),
    { backgroundColor: "#2b846e", borderRadius: 5, barThickness: 16 },
    { indexAxis: "y", scales: { x: axis, y: labels } },
  );
  drawChart(
    stateCanvas.value,
    "doughnut",
    Object.keys(counts),
    Object.values(counts),
    { backgroundColor: colors, borderWidth: 2 },
    { cutout: "73%" },
  );
}

onMounted(drawCharts);
watch(() => props.stats, drawCharts);
onBeforeUnmount(() => {
  for (const canvas of [trendCanvas.value, salesCanvas.value, stateCanvas.value]) {
    if (canvas) Chart.getChart(canvas)?.destroy();
  }
});
</script>

<template>
  <section id="dashboard">
    <header>
      <div>
        <h1>数据看板</h1>
        <p>大学生外卖订单数据分析与管理系统</p>
      </div>
      <button class="primary new" @click="$emit('new')">＋ 新建订单</button>
    </header>

    <div class="metrics">
      <article>
        <span>
          <svg viewBox="0 0 24 24"><path d="M5 3h14v18l-3-2-4 2-4-2-3 2zM9 8h6M9 13h4" /></svg>
          订单总数
        </span>
        <strong id="count">{{ orders.length }}</strong>
        <small id="done">已完成 {{ counts.已完成 ?? 0 }} 笔</small>
      </article>
      <article class="dark">
        <span>
          <svg viewBox="0 0 24 24"><path d="M3 6h18v14H3zM3 6l15-3v3M21 11h-6v4h6" /></svg>
          消费总额
        </span>
        <strong id="total">{{ stats ? money(stats.total) : "" }}</strong>
        <small>仅统计已完成订单</small>
      </article>
      <article>
        <span>
          <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9" /><path d="m9 8 3 4 3-4m-6 4h6m-6 3h6m-3-3v5" /></svg>
          平均客单价
        </span>
        <strong id="average">{{ stats ? money(stats.average) : "" }}</strong>
        <small>消费总额 ÷ 已完成笔数</small>
      </article>
      <article>
        <span>
          <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></svg>
          待处理订单
        </span>
        <strong id="pending">{{ counts.待处理 ?? 0 }}</strong>
        <a id="pendingLink" href="#orders" @click="$emit('pending')">去处理订单 →</a>
      </article>
    </div>

    <article v-if="analysis" class="analysis">
      <details>
        <summary>消费分析<span id="peak">{{ peakText }}</span></summary>
        <div class="row">
          <p id="analysisInfo">{{ analysisInfo }}</p>
          <a href="/api/analysis" download>下载完整分析 CSV ↓</a>
        </div>
        <div id="rankings" :hidden="!analysis.summary.count">
          <div class="scroll">
            <table>
              <thead>
                <tr><th>商家排行</th><th>订单数</th><th>消费金额</th></tr>
              </thead>
              <tbody id="merchants">
                <tr v-for="item in analysis.merchants" :key="item.merchant">
                  <td>{{ item.merchant }}</td>
                  <td>{{ item.count }} 笔</td>
                  <td>{{ money(item.total) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div class="scroll">
            <table>
              <thead>
                <tr><th>热销餐品</th><th>商家</th><th>销量</th></tr>
              </thead>
              <tbody id="dishes">
                <tr v-for="item in analysis.dishes" :key="`${item.dish}-${item.merchant}`">
                  <td>{{ item.dish }}</td>
                  <td>{{ item.merchant }}</td>
                  <td>{{ item.quantity }} 份</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </details>
    </article>

    <div class="panels">
      <article>
        <div class="row">
          <h2>七日订单趋势</h2>
          <small id="period">{{ period }}</small>
        </div>
        <div class="chart">
          <canvas ref="trendCanvas" id="trend" aria-label="每天的订单笔数"></canvas>
        </div>
      </article>
      <article>
        <h2>订单状态分布</h2>
        <div class="ring">
          <div class="circle">
            <canvas ref="stateCanvas" id="stateChart" aria-label="各状态订单占比"></canvas>
            <div><b id="rate">{{ completionRate }}</b><small>完成率</small></div>
          </div>
          <div id="legend">
            <div
              v-for="(name, index) in Object.keys(counts)"
              :key="name"
              :style="{ '--dot': colors[index] }"
            >
              {{ name }}<b>{{ counts[name] }}</b>
            </div>
          </div>
        </div>
      </article>
      <article>
        <div class="row">
          <h2>最新订单</h2>
          <a id="allLink" href="#orders" @click="$emit('all')">查看全部 →</a>
        </div>
        <div class="scroll">
          <table>
            <thead>
              <tr><th>学生</th><th>餐品</th><th>金额</th><th>状态</th></tr>
            </thead>
            <tbody id="recent">
              <tr v-for="order in orders.slice(0, 4)" :key="order.order_id">
                <td>{{ order.student }}</td>
                <td>{{ order.dish }} × {{ order.quantity }}</td>
                <td>{{ money(order.amount) }}</td>
                <td><span class="badge" :class="order.status">{{ order.status }}</span></td>
              </tr>
            </tbody>
          </table>
        </div>
      </article>
      <article>
        <div class="row">
          <h2>分类销量</h2>
          <small id="salesTotal">已完成 {{ analysis?.summary.quantity ?? 0 }} 份</small>
        </div>
        <div class="chart">
          <canvas ref="salesCanvas" id="sales" aria-label="各分类售出份数"></canvas>
        </div>
      </article>
    </div>
  </section>
</template>
