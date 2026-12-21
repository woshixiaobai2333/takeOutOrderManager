<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import Chart from "chart.js/auto";
import MoneyFlow from "./MoneyFlow.vue";
import { money, orderTime } from "../format";
import UiIcon from "./UiIcon.vue";

const props = defineProps({
  orders: { type: Array, required: true },
  stats: { type: Object, default: null },
  analysis: { type: Object, default: null },
});

defineEmits(["new", "pending", "all"]);

const trendCanvas = ref(null);
const stateCanvas = ref(null);
const counts = computed(() => props.stats?.counts ?? {});
const daily = computed(() => props.stats?.daily ?? {});
const sales = computed(() => props.stats?.sales ?? {});
const trendLabel = computed(() =>
  Object.entries(daily.value).map(([day, n]) => day + " " + n + " 笔").join("，"),
);
// 条形长度相对销量最高的分类计算，所有分类都为零时仍保留空轨道。
const maxSales = computed(() => Math.max(1, ...Object.values(sales.value)));
const completionRate = computed(() =>
  props.orders.length
    ? Math.round((counts.value.已完成 / props.orders.length) * 100) + "%"
    : "—",
);
const period = computed(() => {
  const days = Object.keys(daily.value);
  return days.length ? days[0] + " 至 " + days.at(-1) : "";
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

// 把笔数标在折线上方，触屏查看或投屏时也能直接读数。
const dailyLabels = {
  id: "dailyLabels",
  afterDatasetsDraw(chart) {
    const { ctx, data } = chart;
    ctx.save();
    ctx.font = '500 13px -apple-system, "Microsoft YaHei", sans-serif';
    ctx.textAlign = "center";
    ctx.strokeStyle = "white";
    ctx.lineWidth = 3;
    ctx.fillStyle = "#34383e";
    chart.getDatasetMeta(0).data.forEach(({ x, y }, index) => {
      const value = data.datasets[0].data[index];
      ctx.strokeText(value, x, y - 11);
      ctx.fillText(value, x, y - 11);
    });
    ctx.restore();
  },
};

function clearCharts() {
  for (const canvas of [trendCanvas.value, stateCanvas.value]) {
    if (canvas) Chart.getChart(canvas)?.destroy();
  }
}

// 订单保存或导入后，用同一批统计数据重新绘制趋势和状态图。
function drawCharts() {
  clearCharts();
  if (!props.stats) return;
  const options = {
    maintainAspectRatio: false,
    animation: false,
    plugins: { legend: { display: false } },
  };
  const ticks = { color: "#60646c", padding: 6, maxRotation: 0 };
  if (Object.keys(daily.value).length) {
    new Chart(trendCanvas.value, {
      type: "line",
      plugins: [dailyLabels],
      data: {
        labels: Object.keys(daily.value).map((day) => day.slice(5)),
        datasets: [{
          data: Object.values(daily.value),
          borderColor: "#3e63dd",
          borderWidth: 2.4,
          pointBackgroundColor: "white",
          pointRadius: 3.5,
          pointHitRadius: 10,
        }],
      },
      options: {
        ...options,
        layout: { padding: { top: 16, right: 16 } },
        scales: {
          y: {
            beginAtZero: true,
            border: { display: false, dash: [4, 3] },
            grid: { color: "#e0e1e6", tickLength: 16, tickColor: "transparent" },
            ticks: { ...ticks, precision: 0, maxTicksLimit: 6 },
          },
          x: { grid: { display: false }, border: { display: false }, ticks },
        },
      },
    });
  }

  // 环形图按状态取色，与下方图例和订单列表共用同一套颜色。
  const names = Object.keys(counts.value);
  const styles = getComputedStyle(stateCanvas.value);
  new Chart(stateCanvas.value, {
    type: "doughnut",
    data: {
      labels: names,
      datasets: [{
        data: Object.values(counts.value),
        backgroundColor: names.map((name) => styles.getPropertyValue("--" + name).trim()),
        borderWidth: 2,
      }],
    },
    options: { ...options, cutout: "78%" },
  });
}

onMounted(drawCharts);
watch(() => props.stats, drawCharts, { flush: "post" });
onBeforeUnmount(clearCharts);
</script>

<template>
  <section id="dashboard">
    <header>
      <h1>数据看板</h1>
      <button class="primary new" @click="$emit('new')"><UiIcon name="plus" />新建订单</button>
    </header>

    <div class="metrics">
      <article>
        订单总数
        <div>
          <strong id="count">{{ stats ? orders.length : "—" }}</strong>
          <small v-if="stats" id="done">已完成 {{ counts.已完成 }} 笔</small>
        </div>
      </article>
      <article title="仅统计已完成订单">
        消费总额
        <div>
          <strong id="total">
            <MoneyFlow v-if="stats" :value="stats.total" />
            <template v-else>—</template>
          </strong>
        </div>
      </article>
      <article title="消费总额 ÷ 已完成笔数">
        平均客单价
        <div>
          <strong id="average">
            <MoneyFlow v-if="stats" :value="stats.average" />
            <template v-else>—</template>
          </strong>
        </div>
      </article>
      <article>
        待处理订单
        <div>
          <strong id="pending">{{ counts.待处理 ?? "—" }}</strong>
          <a id="pendingLink" href="#orders" @click="$emit('pending')">去处理 <UiIcon name="right" /></a>
        </div>
      </article>
    </div>

    <article v-if="analysis" class="analysis">
      <details>
        <summary>
          <span>消费分析</span>
          <small id="peak">{{ peakText }}</small>
          <span class="toggle"><span>展开</span><span>收起</span> <UiIcon name="down" /></span>
        </summary>
        <div class="row">
          <p id="analysisInfo">{{ analysisInfo }}</p>
          <a href="/api/analysis" download><UiIcon name="download" /> 下载完整分析 CSV</a>
        </div>
        <div v-if="analysis.summary.count" id="rankings">
          <div class="scroll">
            <table>
              <thead>
                <tr><th>商家排行</th><th class="numeric">订单数</th><th class="numeric">消费金额</th></tr>
              </thead>
              <tbody id="merchants">
                <tr v-for="item in analysis.merchants" :key="item.merchant">
                  <td>{{ item.merchant }}</td>
                  <td class="numeric">{{ item.count }} 笔</td>
                  <td class="numeric">{{ money(item.total) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div class="scroll">
            <table>
              <thead>
                <tr><th>热销餐品</th><th>商家</th><th class="numeric">销量</th></tr>
              </thead>
              <tbody id="dishes">
                <tr v-for="item in analysis.dishes" :key="`${item.dish}-${item.merchant}`">
                  <td>{{ item.dish }}</td>
                  <td>{{ item.merchant }}</td>
                  <td class="numeric">{{ item.quantity }} 份</td>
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
          <canvas
            ref="trendCanvas" id="trend" role="img"
            :aria-label="'每天的订单笔数 ' + trendLabel"
          ></canvas>
          <p v-if="stats && !orders.length">暂无订单</p>
        </div>
      </article>
      <article>
        <h2>订单状态分布</h2>
        <div class="ring">
          <div class="circle">
            <canvas ref="stateCanvas" id="stateChart" aria-label="各状态订单占比" :class="{ blank: !orders.length }"></canvas>
            <div><b id="rate">{{ completionRate }}</b><small>完成率</small></div>
          </div>
          <div id="legend">
            <div v-for="(count, name) in counts" :key="name">
              <span class="badge" :class="name">{{ name }}</span>
              <b>{{ count }} 笔</b>
            </div>
          </div>
        </div>
      </article>
      <article>
        <div class="row">
          <h2>最新订单</h2>
          <a id="allLink" href="#orders" @click="$emit('all')">查看全部 <UiIcon name="right" /></a>
        </div>
        <div class="scroll">
          <table>
            <thead>
              <tr>
                <th class="time">下单时间</th><th>学生</th><th>餐品</th>
                <th class="numeric">金额</th><th>状态</th>
              </tr>
            </thead>
            <tbody id="recent">
              <tr v-for="order in orders.slice(0, 4)" :key="order.order_id">
                <td class="time" :title="orderTime(order.order_time)">{{ orderTime(order.order_time).slice(5) }}</td>
                <td><span class="student" :title="order.student">{{ order.student }}</span></td>
                <td><span class="dish" :title="order.dish">{{ order.dish }}</span> × {{ order.quantity }}</td>
                <td class="numeric">{{ money(order.amount) }}</td>
                <td><span class="badge" :class="order.status">{{ order.status }}</span></td>
              </tr>
              <tr v-if="stats && !orders.length"><td class="empty" colspan="5">暂无订单</td></tr>
            </tbody>
          </table>
        </div>
      </article>
      <article>
        <div class="row">
          <h2>分类销量</h2>
          <small id="salesTotal">已完成 {{ analysis?.summary.quantity ?? 0 }} 份</small>
        </div>
        <div id="sales" aria-label="各分类售出份数">
          <div v-for="(quantity, name) in sales" :key="name" class="sales-row">
            <span>{{ name }}</span>
            <div class="track"><div :style="{ width: quantity / maxSales * 100 + '%' }"></div></div>
            <b>{{ quantity }}</b>
          </div>
        </div>
      </article>
    </div>
  </section>
</template>

<style scoped>
#dashboard {
  padding-bottom: 0;
}

.metrics, #rankings, .panels {
  display: grid;
}

.metrics {
  grid-template-columns: repeat(4, minmax(0, 1fr));
  background: var(--subtle);
  padding-block: 20px;
}

.metrics article {
  padding-inline: clamp(16px, 2.3vw, 32px) 8px;
  color: #535761;
}

.metrics article + article {
  border-left: var(--line);
}

.metrics article div {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 2px 15px;
  margin-top: 5px;
}

.metrics strong {
  font-size: clamp(23px, 2.2vw, 30px);
  line-height: 1.2;
  font-weight: 600;
  color: var(--ink);
  overflow-wrap: anywhere;
}

a svg, .toggle svg {
  width: 14px;
  height: 14px;
  vertical-align: -2px;
}

/* 收起时只显示高峰，展开后保留原有的两个排行和下载入口。 */
.analysis {
  border-bottom: var(--line);
}

summary {
  display: flex;
  align-items: center;
  gap: 22px;
  min-height: 58px;
  padding-block: 10px;
  list-style: none;
}

summary::-webkit-details-marker {
  display: none;
}

details:not([open]) .toggle span:last-of-type,
details[open] .toggle span:first-child {
  display: none;
}

summary > span:first-child {
  font-size: 16px;
  font-weight: 600;
  white-space: nowrap;
}

.toggle {
  margin-left: auto;
  color: var(--link);
  white-space: nowrap;
}

summary:hover .toggle {
  text-decoration: underline;
}

details[open] .toggle svg {
  transform: rotate(180deg);
}

.analysis .row {
  margin-bottom: 16px;
}

#rankings {
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 24px;
  padding-bottom: 24px;
}

.panels {
  grid-template-columns: 3fr 2fr;
  --gutter: clamp(18px, 2.6vw, 36px);
  --chart-height: clamp(156px, 21.33vh, 210px);
}

.panels article {
  min-width: 0;
  padding-block: 23px;
}

.panels article:nth-child(odd) {
  padding-right: var(--gutter);
}

.panels article:nth-child(even) {
  border-left: var(--line);
  padding-left: var(--gutter);
}

.panels article:nth-child(-n+2) {
  border-bottom: var(--line);
}

.panels .scroll, .chart, .ring, #sales {
  margin-top: 18px;
}

.panels .numeric {
  padding-right: var(--gutter);
}

/* 看板保留金额、数量和状态的空间，订单管理中可查看完整的长名称。 */
#recent .student, #recent .dish {
  display: inline-block;
  vertical-align: bottom;
  max-width: 6em;
  overflow: hidden;
  text-overflow: ellipsis;
}

#recent .dish {
  max-width: 12em;
}

.chart, .ring {
  position: relative;
  height: var(--chart-height);
}

.chart p {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
}

.ring {
  display: flex;
  align-items: center;
  justify-content: space-evenly;
  gap: 20px;
}

.circle {
  position: relative;
  width: min(48%, 168px, var(--chart-height));
  aspect-ratio: 1;
}

.circle canvas, .circle div {
  position: absolute;
  inset: 0;
}

.circle .blank {
  border-radius: 50%;
  box-shadow: inset 0 0 0 16px var(--subtle);
}

.circle div {
  display: grid;
  align-content: center;
  text-align: center;
  pointer-events: none;
}

.circle b {
  font-size: clamp(20px, 2vw, 26px);
  font-weight: 600;
}

#legend {
  width: 38%;
  min-width: 118px;
}

#legend div {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  padding-block: 9px;
  white-space: nowrap;
}

#legend b, .sales-row b {
  font-weight: 500;
  text-align: right;
}

/* 柱旁直接列出份数，每个分类共享同一列宽，标签较长时仍能比较。 */
#sales {
  display: grid;
  grid-template-columns: auto 1fr minmax(3ch, auto);
  align-items: center;
  column-gap: 18px;
  min-height: 213px;
}

.sales-row {
  display: contents;
}

.sales-row span {
  max-width: 8em;
  overflow-wrap: anywhere;
  padding-block: 6px;
}

.track {
  background: #eef1f9;
}

.track div {
  height: 12px;
  background: #5474df;
}

@media (min-width: 961px) and (max-height: 820px) {
  header, .panels article, .metrics {
    padding-block: 14px;
  }

  summary {
    min-height: 46px;
  }

  .panels .scroll, .chart, .ring, #sales {
    margin-top: 12px;
  }

  .panels th, .panels td {
    padding-block: 8px;
  }

  #sales {
    min-height: 193px;
  }
}

@media (max-width: 960px) {
  .panels, #rankings {
    grid-template-columns: minmax(0, 1fr);
  }

  .panels article:nth-child(n) {
    border: 0;
    border-bottom: var(--line);
    padding: 18px 0;
  }

  .ring {
    max-width: 480px;
    margin-inline: auto;
  }

  #sales {
    min-height: 172px;
  }
}

@media (max-width: 760px) {
  .metrics {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    row-gap: 18px;
    padding-block: 16px;
  }

  .metrics article:nth-child(odd) {
    border: 0;
  }

  .metrics article div, summary {
    column-gap: 10px;
  }

  .metrics article {
    padding-inline: 12px 4px;
    font-size: 13px;
  }

  .metrics strong {
    font-size: clamp(18px, 5.7vw, 23px);
  }

  .metrics small, #period {
    font-size: 12px;
  }
}

@media (max-width: 540px) {
  .time {
    display: none;
  }

  .panels th, .panels td {
    padding-inline: 5px;
    font-size: 13px;
  }

  #recent .student {
    max-width: 3em;
  }

  #recent .dish {
    max-width: min(8em, 21vw);
  }

  #peak {
    font-size: 12px;
    overflow-wrap: anywhere;
  }

  .ring {
    --chart-height: 152px;
  }
}

@media (max-width: 360px) {
  summary {
    display: grid;
    grid-template-columns: 1fr auto;
    row-gap: 3px;
  }

  #peak {
    grid-row: 2;
    grid-column: 1 / -1;
  }
}
</style>
