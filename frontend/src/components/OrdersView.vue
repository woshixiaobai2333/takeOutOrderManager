<script setup>
import { computed, ref, watch } from "vue";
import { RadioGroupItem, RadioGroupRoot } from "reka-ui";
import { searchOrders } from "../orderSearch";
import { money, orderTime } from "../format";
import OrderActions from "./OrderActions.vue";
import UiIcon from "./UiIcon.vue";

const props = defineProps({
  orders: { type: Array, required: true },
  statuses: { type: Array, required: true },
  keyword: { type: String, default: "" },
  exact: Boolean,
  status: { type: String, default: "" },
});
const emit = defineEmits(["new", "edit", "change", "update:keyword", "update:status"]);

// 先查全部订单，再对结果分页，避免漏掉其他页的匹配项。
const pageSize = 8;
const page = ref(1);
const filteredOrders = computed(() =>
  searchOrders(props.orders, props.keyword, props.status, props.exact),
);
const pageCount = computed(() => Math.max(1, Math.ceil(filteredOrders.value.length / pageSize)));
const visibleOrders = computed(() => {
  const start = (page.value - 1) * pageSize;
  return filteredOrders.value.slice(start, start + pageSize);
});

// 更换条件回到第一页。删除或处理完当前页最后一笔时回到有效页码。
watch([() => props.keyword, () => props.status, () => props.exact], () => { page.value = 1; });
watch(pageCount, (count) => { page.value = Math.min(page.value, count); });
// 新录入的订单排在最前面，保存后也应当直接可见。
watch(() => props.orders.length, (count, previous) => {
  if (count > previous) page.value = 1;
});

function turnPage(next) {
  page.value = next;
  window.scrollTo(0, 0);
}

function resetFilters() {
  emit("update:keyword", "");
  emit("update:status", "");
}
</script>

<template>
  <section id="orders">
    <header>
      <h1>订单管理</h1>
      <div class="actions">
        <a class="button" href="/api/export"><UiIcon name="download" />导出全部 CSV</a>
        <button class="primary new" @click="emit('new')"><UiIcon name="plus" />新建订单</button>
      </div>
    </header>

    <div class="panel">
      <div class="filters">
        <RadioGroupRoot
          id="filter" class="section-tabs" aria-label="订单状态" orientation="horizontal"
          :model-value="status" @update:model-value="emit('update:status', $event)"
        >
          <RadioGroupItem value="">全部</RadioGroupItem>
          <RadioGroupItem v-for="item in statuses" :key="item" :value="item">{{ item }}</RadioGroupItem>
        </RadioGroupRoot>
        <label class="search">
          <UiIcon name="search" />
          <input
            id="search" type="search" placeholder="订单号、学生、商家或餐品" aria-label="搜索订单"
            :value="keyword" @input="emit('update:keyword', $event.target.value)"
          >
        </label>
        <button v-if="keyword || status" class="text-button reset" @click="resetFilters">重置</button>
      </div>

      <table aria-label="订单列表">
        <thead>
          <tr>
            <th>餐品 / 商家</th>
            <th>学生</th>
            <th>下单时间 / 订单号</th>
            <th class="numeric">金额</th>
            <th>状态</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody id="list">
          <tr v-for="order in visibleOrders" :key="order.order_id" class="order-row">
            <td class="shop">
              <strong>{{ order.dish }}</strong> <span>{{ order.category }}</span>
              <small>{{ order.merchant }}</small>
            </td>
            <td class="student">{{ order.student }}</td>
            <td class="reference">
              <time :datetime="order.order_time">{{ orderTime(order.order_time) }}</time>
              <small>{{ order.order_id }}</small>
            </td>
            <td class="numeric amount">
              <strong>{{ money(order.amount) }}</strong>
              <small>{{ money(order.price) }} × {{ order.quantity }}</small>
            </td>
            <td class="state"><span class="badge" :class="order.status">{{ order.status }}</span></td>
            <td class="operations">
              <div>
                <OrderActions
                  :order="order" @edit="emit('edit', $event)"
                  @change="(row, target) => emit('change', row, target)"
                />
              </div>
            </td>
          </tr>
          <tr v-if="!filteredOrders.length" class="empty-row">
            <td class="empty" colspan="6">{{ keyword || status ? "没有符合条件的订单" : "暂无订单" }}</td>
          </tr>
        </tbody>
      </table>

      <footer class="row">
        <small id="found" role="status">共 {{ filteredOrders.length }} 笔</small>
        <nav v-if="pageCount > 1" class="pages" aria-label="订单分页">
          <button class="icon-button" aria-label="上一页" :disabled="page === 1" @click="turnPage(page - 1)">
            <UiIcon name="left" />
          </button>
          <span aria-live="polite">第 {{ page }} / {{ pageCount }} 页</span>
          <button class="icon-button" aria-label="下一页" :disabled="page === pageCount" @click="turnPage(page + 1)">
            <UiIcon name="right" />
          </button>
        </nav>
      </footer>
    </div>
  </section>
</template>

<style scoped>
.filters, footer {
  padding-inline: var(--inset);
}

.filters {
  gap: 16px;
}

.search {
  position: relative;
  margin-left: auto;
  width: clamp(275px, 27vw, 380px);
}

.search svg {
  position: absolute;
  left: 12px;
  top: calc(50% - 8px);
  color: var(--muted);
}

#search {
  width: 100%;
  padding-left: 36px;
  font-weight: 400;
  border-radius: 8px;
}

#search:not(:focus) {
  border-color: #dce1ea;
}

th {
  position: sticky;
  top: var(--bar-height);
  z-index: 1;
}

.order-row:hover {
  background: #f8faff;
}

.reference, .shop, .student {
  white-space: normal;
  overflow-wrap: anywhere;
}

.reference time, .amount small {
  white-space: nowrap;
}

.shop span {
  margin-left: 5px;
  color: var(--muted);
  font-size: 12px;
}

td strong {
  font-weight: 600;
  font-size: 15px;
}

td small {
  margin-top: 3px;
}

.operations div, .pages {
  display: flex;
  align-items: center;
  gap: 16px;
}

footer {
  padding-block: 14px;
}

.pages {
  gap: 12px;
  font-size: 13px;
}

.pages button {
  border: var(--line);
  height: 36px;
  width: 36px;
}

.pages button:hover:not(:disabled) {
  background: #edf2ff;
  color: var(--link);
}

@media (min-width: 821px) {
  th, td {
    padding-block: 13px;
  }

  .shop, th:first-child {
    width: 24%;
    padding-left: var(--inset);
  }

  .student {
    width: 12%;
  }

  .reference {
    width: 22%;
  }

  .amount, th.numeric {
    padding-right: clamp(16px, 2.6vw, 54px);
  }

  .operations, th:last-child {
    width: 1%;
    min-width: calc(136px + var(--inset));
    padding-right: var(--inset);
  }
}

/* 手机按单阅读，订单号、时间和价格明细保留，操作紧邻对应的学生。 */
@media (max-width: 820px) {
  .filters {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    gap: 0;
    padding-bottom: 16px;
  }

  #filter {
    grid-column: 1 / -1;
    margin-bottom: 14px;
    border-bottom: var(--line);
    justify-content: space-between;
  }

  .search {
    grid-column: 1;
    width: 100%;
  }

  #search::placeholder {
    font-size: 14px;
  }

  .reset {
    margin-left: 14px;
    min-height: 38px;
  }

  table, tbody, .empty-row {
    display: block;
  }

  thead {
    position: absolute;
    clip-path: inset(50%);
    width: 1px;
    height: 1px;
    overflow: hidden;
  }

  .order-row {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    grid-template-areas:
      "reference state"
      "shop amount"
      "student operations";
    gap: 12px 10px;
    align-items: center;
    padding: 16px var(--inset);
    border-top: var(--line);
  }

  .order-row td {
    border: none;
    padding: 0;
  }

  .reference {
    display: flex;
    flex-wrap: wrap;
    gap: 2px 10px;
    grid-area: reference;
    font-size: 12px;
    color: var(--muted);
  }

  .reference small {
    margin: 0;
    font-size: inherit;
  }

  .state {
    grid-area: state;
    justify-self: end;
    font-size: 13px;
  }

  .shop {
    grid-area: shop;
  }

  .student {
    grid-area: student;
  }

  .student::before {
    content: "学生 ";
    color: var(--muted);
  }

  .amount {
    grid-area: amount;
  }

  .operations {
    grid-area: operations;
    justify-self: end;
  }

  .operations :deep(.no-actions) {
    display: none;
  }

  .operations div {
    gap: 22px;
  }

  .empty {
    display: block;
    border-top: var(--line);
  }

  footer {
    border-top: var(--line);
  }
}

@media (max-width: 480px) {
  .reference {
    flex-direction: column;
  }

  .actions {
    gap: 6px;
  }

  .actions .button {
    padding-inline: 0;
    background: none;
    border-color: transparent;
    color: var(--link);
    margin-right: 4px;
  }
}
</style>
