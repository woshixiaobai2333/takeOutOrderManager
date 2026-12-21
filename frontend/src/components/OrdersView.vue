<script setup>
import { computed, ref } from "vue";
import {
  AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription,
  AlertDialogOverlay, AlertDialogPortal, AlertDialogRoot, AlertDialogTitle,
  RadioGroupItem, RadioGroupRoot,
} from "reka-ui";
import { searchOrders } from "../orderSearch";
import { money, orderTime } from "../format";
import UiIcon from "./UiIcon.vue";

const props = defineProps({
  orders: { type: Array, required: true },
  statuses: { type: Array, required: true },
  keyword: { type: String, default: "" },
  status: { type: String, default: "" },
});

const emit = defineEmits(["new", "edit", "change", "update:keyword", "update:status"]);

const filteredOrders = computed(() => searchOrders(props.orders, props.keyword, props.status));
const pending = ref(null);
const verbs = { 已完成: "完成", 已取消: "取消", 删除: "删除" };

// 多个操作共用一张确认框，只有明确确认后才交给 App 提交。
function ask(order, status) {
  pending.value = { order, status, trigger: document.activeElement };
}

function confirmChange() {
  const { order, status } = pending.value;
  emit("change", order, status);
}

function dismiss() {
  pending.value.trigger?.focus({ preventScroll: true });
  pending.value = null;
}
</script>

<template>
  <section id="orders">
    <header>
      <h1>订单管理</h1>
      <div class="actions">
        <a class="button" href="/api/export"><UiIcon name="download" />导出全部 CSV</a>
        <button class="primary new" @click="$emit('new')"><UiIcon name="plus" />新建订单</button>
      </div>
    </header>

    <div class="filters">
      <label class="search">
        <UiIcon name="search" />
        <input
          id="search"
          type="search"
          placeholder="搜索订单号、学生、商家或餐品"
          aria-label="搜索订单"
          :value="keyword"
          @input="$emit('update:keyword', $event.target.value)"
        >
      </label>
      <RadioGroupRoot
        id="filter" aria-label="订单状态" orientation="horizontal"
        :model-value="status" @update:model-value="$emit('update:status', $event)"
      >
        <RadioGroupItem value="">全部</RadioGroupItem>
        <RadioGroupItem v-for="item in statuses" :key="item" :value="item">{{ item }}</RadioGroupItem>
      </RadioGroupRoot>
      <small id="found" role="status">共 {{ filteredOrders.length }} 笔</small>
    </div>

    <table aria-label="订单列表">
      <thead>
        <tr>
          <th>订单号 / 时间</th>
          <th>学生</th>
          <th>商家 / 餐品</th>
          <th class="numeric">单价 × 份数</th>
          <th class="numeric">金额</th>
          <th>状态</th>
          <th title="待处理订单可以编辑、完成或取消，已取消订单可以删除。">操作</th>
        </tr>
      </thead>
      <tbody id="list">
        <tr v-for="order in filteredOrders" :key="order.order_id" class="order-row">
          <td class="reference">
            {{ order.order_id }}
            <small>{{ orderTime(order.order_time) }}</small>
          </td>
          <td class="student">{{ order.student }}</td>
          <td class="shop">
            {{ order.merchant }}
            <small>{{ order.dish }} · {{ order.category }}</small>
          </td>
          <td class="numeric price">{{ money(order.price) }} × {{ order.quantity }}</td>
          <td class="numeric amount">{{ money(order.amount) }}</td>
          <td class="state"><span class="badge" :class="order.status">{{ order.status }}</span></td>
          <td class="operations">
            <template v-if="order.status === '待处理'">
              <button class="text-button" @click="$emit('edit', order)">编辑</button>
              <button class="text-button" @click="ask(order, '已完成')">完成</button>
              <button class="text-button danger" @click="ask(order, '已取消')">取消</button>
            </template>
            <button
              v-else-if="order.status === '已取消'"
              class="text-button danger"
              @click="ask(order, '删除')"
            >删除</button>
            <span v-else>—</span>
          </td>
        </tr>
        <tr v-if="!filteredOrders.length" class="empty-row">
          <td class="empty" colspan="7">{{ keyword || status ? "没有符合条件的订单" : "暂无订单" }}</td>
        </tr>
      </tbody>
    </table>
    <AlertDialogRoot v-if="pending" default-open @update:open="!$event && dismiss()">
      <AlertDialogPortal>
        <AlertDialogOverlay class="overlay" />
        <AlertDialogContent class="popup confirm">
          <AlertDialogTitle>确认{{ verbs[pending.status] }}订单？</AlertDialogTitle>
          <AlertDialogDescription>
            {{ pending.order.student }} 的 {{ pending.order.dish }} × {{ pending.order.quantity }}，
            合计 {{ money(pending.order.amount) }}。
            <small>订单号 {{ pending.order.order_id }}</small>
            <span v-if="pending.status === '删除'">删除后无法恢复。</span>
          </AlertDialogDescription>
          <div class="actions">
            <AlertDialogCancel>返回</AlertDialogCancel>
            <AlertDialogAction
              class="primary" :class="{ destructive: pending.status !== '已完成' }"
              @click="confirmChange"
            >确认{{ verbs[pending.status] }}</AlertDialogAction>
          </div>
        </AlertDialogContent>
      </AlertDialogPortal>
    </AlertDialogRoot>
  </section>
</template>

<style scoped>
.filters {
  margin-bottom: 16px;
}

.search {
  position: relative;
  width: 340px;
  max-width: 100%;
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
}

#filter {
  display: flex;
  gap: 2px;
  padding: 3px;
  background: #f0f1f3;
  border-radius: 7px;
}

#filter button {
  background: transparent;
  padding: 4px 13px;
  border: 0;
  border-radius: 4px;
  color: var(--muted);
}

#filter button:hover {
  color: var(--ink);
}

#filter button[data-state="checked"] {
  color: var(--ink);
  background: white;
  box-shadow: 0 1px 3px #1c202426, 0 0 0 1px #1c202409;
}

.confirm {
  padding: 24px;
  width: 400px;
}

.confirm p {
  margin: 12px 0 24px;
  overflow-wrap: anywhere;
}

.confirm small {
  display: block;
  margin-top: 4px;
}

.confirm .actions {
  justify-content: flex-end;
}

.destructive {
  background: var(--danger);
}

.destructive:hover {
  background: #94221e;
}

#found {
  margin-left: auto;
}

th {
  position: sticky;
  top: var(--bar-height);
  z-index: 1;
}

.order-row:hover {
  background: #f6f9fe;
}

.reference, .shop, .student {
  white-space: normal;
  overflow-wrap: anywhere;
}

.amount {
  font-weight: 600;
}

.operations {
  width: 14%;
  color: var(--muted);
}

.operations button {
  min-height: 32px;
}

.operations button + button {
  margin-left: 16px;
}

.danger {
  color: var(--danger);
}

@media (min-width: 901px) {
  .reference {
    width: 20%;
    min-width: 150px;
  }

  .student {
    width: 11%;
  }

  .shop {
    width: 23%;
  }

  .amount, th:nth-child(5) {
    padding-right: clamp(20px, 3vw, 48px);
  }
}

/* 小屏按订单分组排版，保留单价、份数和可执行的操作。 */
@media (max-width: 900px) {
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
    grid-template-columns: minmax(0, 1fr) auto auto;
    grid-template-areas:
      "reference reference state"
      "shop shop amount"
      "shop shop price"
      "student operations operations";
    gap: 3px 8px;
    align-items: center;
    padding-block: 12px;
    border-top: var(--line);
  }

  .reference {
    display: flex;
    flex-wrap: wrap;
    gap: 0 12px;
    grid-area: reference;
    font-size: 12px;
    color: var(--muted);
  }

  .reference small {
    display: inline-block;
    font-size: inherit;
  }

  .state {
    grid-area: state;
    justify-self: end;
    font-size: 13px;
  }

  .shop {
    grid-area: shop;
    font-weight: 600;
  }

  .student {
    grid-area: student;
  }

  .student::before {
    content: "学生 ";
    color: var(--muted);
  }

  .price {
    grid-area: price;
    color: var(--muted);
    font-size: 13px;
  }

  .amount {
    grid-area: amount;
    font-size: 16px;
  }

  .operations {
    grid-area: operations;
    width: auto;
    justify-self: end;
  }

  .operations span {
    display: none;
  }

  .operations button {
    min-height: 40px;
  }

  .order-row td {
    border: none;
    padding: 0;
  }

  .empty {
    display: block;
    border-top: var(--line);
  }
}

@media (max-width: 820px) {
  #filter button {
    padding-inline: clamp(6px, 2.4vw, 13px);
  }

  .search {
    width: 100%;
  }

  #search::placeholder {
    font-size: 14px;
  }
}

@media (max-width: 600px) {
  #filter button {
    font-size: 13px;
    padding-inline: clamp(5px, 2vw, 12px);
  }

  .actions {
    gap: 6px;
  }

  .actions > * {
    padding-inline: 9px;
    gap: 4px;
    font-size: 13px;
  }
}
</style>
