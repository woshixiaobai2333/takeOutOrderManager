<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import Chart from "chart.js/auto";
import { RadioGroupItem, RadioGroupRoot } from "reka-ui";
import OrderActions from "./OrderActions.vue";
import { money, orderTime } from "../format";
import UiIcon from "./UiIcon.vue";

const props = defineProps({
  orders: { type: Array, required: true },
  stats: { type: Object, required: true },
});

const emit = defineEmits(["new", "orders", "select", "change"]);

// 默认展示待办。切换到最新订单时沿用接口的时间倒序，不改变订单管理页的筛选。
const queue = ref("pending");
const pendingOnly = computed(() => queue.value === "pending");
const preview = computed(() => {
  const rows = pendingOnly.value
    ? props.orders.filter((order) => order.status === "待处理")
    : props.orders;
  return rows.slice(0, 4);
});

const trendCanvas = ref(null);
const stateCanvas = ref(null);
const counts = computed(() => props.stats.counts);
const daily = computed(() => props.stats.daily);
const trendLabel = computed(() =>
  Object.entries(daily.value).map(([day, n]) => day + " " + n + " 笔").join("，"),
);
const completionRate = computed(() =>
  props.orders.length
    ? Math.round((counts.value.已完成 / props.orders.length) * 100) + "%"
    : "—",
);
const period = computed(() => {
  const days = Object.keys(daily.value);
  return days.length ? days[0] + " 至 " + days.at(-1) : "";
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
    ctx.fillStyle = "#3c4a64";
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
  const options = {
    maintainAspectRatio: false,
    animation: false,
    plugins: { legend: { display: false } },
  };
  const ticks = { color: "#69768c", padding: 6, maxRotation: 0 };
  if (Object.keys(daily.value).length) {
    new Chart(trendCanvas.value, {
      type: "line",
      plugins: [dailyLabels],
      data: {
        labels: Object.keys(daily.value).map((day) => day.slice(5)),
        datasets: [{
          data: Object.values(daily.value),
          borderColor: "#3e63dd",
          borderWidth: 2.6,
          cubicInterpolationMode: "monotone",
          fill: true,
          backgroundColor({ chart }) {
            const area = chart.chartArea;
            if (!area) return "transparent";
            const fill = chart.ctx.createLinearGradient(0, area.top, 0, area.bottom);
            fill.addColorStop(0, "rgba(62, 99, 221, .16)");
            fill.addColorStop(1, "rgba(62, 99, 221, .01)");
            return fill;
          },
          pointBackgroundColor: "white",
          pointRadius: 3.5,
          pointHitRadius: 10,
        }],
      },
      options: {
        ...options,
        layout: { padding: { top: 22, right: 16 } },
        scales: {
          y: {
            beginAtZero: true,
            border: { display: false, dash: [4, 3] },
            grid: { color: "#e2e7f0", tickLength: 6, tickColor: "transparent" },
            ticks: { ...ticks, precision: 0, maxTicksLimit: 6 },
          },
          x: {
            grid: { display: false },
            border: { display: false },
            ticks: { ...ticks, maxTicksLimit: ({ chart }) => chart.width < 280 ? 4 : 7 },
          },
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
    options: { ...options, cutout: "76%" },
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
      <button class="primary new" @click="emit('new')"><UiIcon name="plus" />新建订单</button>
    </header>

    <article class="panel queue">
      <div class="row">
        <RadioGroupRoot v-model="queue" class="section-tabs" aria-label="看板订单" orientation="horizontal">
          <RadioGroupItem value="pending">待处理订单 <small id="pending">{{ counts.待处理 }}</small></RadioGroupItem>
          <RadioGroupItem value="recent">最新订单</RadioGroupItem>
        </RadioGroupRoot>
        <a
          :id="pendingOnly ? 'pendingLink' : 'allLink'" href="#orders"
          @click.prevent="emit('orders', pendingOnly ? '待处理' : '')"
        >查看全部 <UiIcon name="right" width="14" height="14" /></a>
      </div>

      <ul v-if="preview.length" id="recent">
        <li v-for="order in preview" :key="order.order_id">
          <div class="meal">
            <strong :title="order.dish">{{ order.dish }}</strong> <span>× {{ order.quantity }}</span>
            <small :title="order.merchant">{{ order.merchant }}</small>
          </div>
          <span class="student"><UiIcon name="user" /><span :title="order.student">{{ order.student }}</span></span>
          <time :datetime="order.order_time" :title="orderTime(order.order_time)">
            <span>{{ order.order_time.slice(0, 5) }}</span>{{ orderTime(order.order_time).slice(5) }}
          </time>
          <b class="numeric">{{ money(order.amount) }}</b>
          <div class="quick-actions">
            <OrderActions
              v-if="pendingOnly" :order="order" preview
              @change="(row, status) => emit('change', row, status)"
            />
            <span v-else class="badge" :class="order.status">{{ order.status }}</span>
            <a
              href="#orders" :aria-label="'查看订单 ' + order.order_id"
              @click.prevent="emit('select', order.order_id)"
            >查看 <UiIcon name="right" width="14" height="14" /></a>
          </div>
        </li>
      </ul>
      <p v-else class="empty">{{ pendingOnly ? '暂无待处理订单' : '暂无订单' }}</p>
    </article>

    <div class="split">
      <article class="panel">
        <div class="row">
          <h2>七日订单趋势</h2>
          <small v-if="period" id="period"><UiIcon name="calendar" />{{ period }}</small>
        </div>
        <div class="chart">
          <canvas
            ref="trendCanvas" id="trend" role="img" :hidden="!period"
            :aria-label="'每天的订单笔数 ' + trendLabel"
          ></canvas>
          <p v-if="!orders.length">暂无订单</p>
        </div>
      </article>
      <article class="panel">
        <div class="row">
          <h2>订单状态分布</h2>
          <a href="#orders" @click.prevent="emit('orders', '')">
            共 <span id="count">{{ orders.length }}</span> 笔 <UiIcon name="right" width="14" height="14" />
          </a>
        </div>
        <div class="ring">
          <div class="circle">
            <canvas ref="stateCanvas" id="stateChart" aria-hidden="true" :class="{ blank: !orders.length }"></canvas>
            <div><b id="rate">{{ completionRate }}</b><small>完成率</small></div>
          </div>
          <div id="legend">
            <a v-for="(count, name) in counts" :key="name" href="#orders" @click.prevent="emit('orders', name)">
              <span class="badge" :class="name">{{ name }}</span>
              <b>{{ count }} 笔</b>
              <UiIcon name="right" width="14" height="14" />
            </a>
          </div>
        </div>
      </article>
    </div>
  </section>
</template>

<style scoped>
.queue {
  padding-inline: var(--inset);
}

a, .student, #period, .quick-actions {
  display: inline-flex;
  align-items: center;
}

a {
  min-height: 36px;
  gap: 5px;
}

#recent {
  list-style: none;
  padding: 0;
  margin: 0;
}

li {
  display: grid;
  grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr) auto minmax(95px, .85fr) auto;
  align-items: center;
  gap: 12px clamp(20px, 3.5vw, 64px);
  padding-block: 19px;
  border-top: var(--line);
}

.meal {
  display: grid;
  grid-template-columns: minmax(0, max-content) auto;
  align-items: baseline;
}

/* 看板仅预览一行名称，点击查看可读完整订单，避免长名称挤走待办操作。 */
.meal strong, .meal small, .student span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.meal strong, .numeric {
  font-size: 16px;
  font-weight: 600;
}

.meal span {
  margin-left: 4px;
  white-space: nowrap;
  color: var(--muted);
}

.meal small {
  grid-column: 1 / -1;
  margin-top: 3px;
}

.student, #period {
  gap: 8px;
}

.student svg, time, .quick-actions a {
  color: var(--muted);
}

.quick-actions {
  gap: clamp(14px, 2vw, 32px);
  justify-content: flex-end;
}

.quick-actions a:hover {
  color: var(--link);
}

.queue .empty {
  border-top: var(--line);
  padding-block: 48px;
}

.split {
  --chart-height: clamp(220px, 26vh, 294px);
}

.split article {
  padding: 20px var(--inset) 24px;
}

.split .row {
  min-height: 36px;
}

.chart, .ring {
  position: relative;
  margin-top: 16px;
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
  gap: clamp(16px, 2vw, 32px);
}

.circle {
  position: relative;
  width: min(48%, 184px, var(--chart-height));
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
  font-size: clamp(22px, 2vw, 28px);
  font-weight: 600;
}

#legend {
  flex: 1;
  max-width: 180px;
}

#legend a {
  color: var(--ink);
  display: flex;
  gap: 8px;
  padding-block: 13px;
  white-space: nowrap;
}

#legend a + a {
  border-top: var(--line);
}

#legend b {
  font-weight: 600;
  margin-left: auto;
}

#legend svg {
  color: #9da9bc;
}

#legend a:hover, #legend a:hover svg {
  color: var(--link);
  text-decoration: none;
}

@media (max-width: 1080px) {
  li {
    column-gap: 20px;
  }

  #period svg {
    display: none;
  }
}

@media (max-width: 820px) {
  .split {
    --chart-height: 200px;
  }

  .ring {
    max-width: 480px;
    margin-inline: auto;
  }

  li {
    grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr) auto auto;
    grid-template-areas:
      "meal student amount actions"
      "meal time amount actions";
    row-gap: 3px;
  }

  .student {
    grid-area: student;
  }

  .student svg {
    display: none;
  }

  .meal {
    grid-area: meal;
  }

  .numeric {
    grid-area: amount;
  }

  .quick-actions {
    grid-area: actions;
  }

  time {
    grid-area: time;
    font-size: 13px;
  }
}

@media (max-width: 600px) {
  .queue .row {
    gap: 6px;
  }

  li {
    grid-template-columns: minmax(0, 1fr) auto auto;
    grid-template-areas:
      "meal meal amount"
      "student actions actions"
      "time actions actions";
    gap: 2px 8px;
    padding-block: 15px;
  }

  .meal {
    margin-bottom: 8px;
  }

  .numeric {
    align-self: start;
  }

  .meal strong, .numeric {
    font-size: 15px;
  }

  .student {
    font-weight: 500;
  }

  .queue a, #period {
    font-size: 13px;
    gap: 3px;
  }

  .split article {
    padding-block: 14px 18px;
  }

  .ring {
    height: 164px;
    gap: 12px;
  }

  .circle {
    width: min(46%, 154px);
  }

  #legend a {
    font-size: 13px;
    gap: 4px;
  }
}

@media (max-width: 380px) {
  .section-tabs {
    gap: 12px;
  }

  .section-tabs button {
    font-size: 14px;
  }

  .queue .row a svg, #legend svg, time span {
    display: none;
  }

  #period {
    font-size: 12px;
  }
}
</style>
