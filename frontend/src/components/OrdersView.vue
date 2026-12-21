<script setup>
import { computed } from "vue";
import { money, orderTime } from "../format";

const props = defineProps({
  orders: { type: Array, required: true },
  statuses: { type: Array, required: true },
  keyword: { type: String, default: "" },
  status: { type: String, default: "" },
});

defineEmits(["new", "edit", "change", "update:keyword", "update:status"]);

// 在本地筛选已经取回的订单，不需要重新请求后端。
const filteredOrders = computed(() => {
  const word = props.keyword.trim().toLowerCase();
  return props.orders.filter((order) => {
    const text = [order.order_id, order.student, order.merchant, order.dish]
      .join(" ")
      .toLowerCase();
    return text.includes(word) && (!props.status || order.status === props.status);
  });
});
</script>

<template>
  <section id="orders">
    <header>
      <div>
        <h1>订单管理</h1>
        <p>待处理订单可以编辑、完成或取消，已取消订单可以删除。</p>
      </div>
      <div class="actions">
        <a class="button" href="/api/export">导出全部 CSV</a>
        <button class="primary new" @click="$emit('new')">＋ 新建订单</button>
      </div>
    </header>

    <article>
      <div class="filters">
        <input
          id="search"
          type="search"
          placeholder="搜索订单号、学生、商家或餐品"
          aria-label="搜索订单"
          :value="keyword"
          @input="$emit('update:keyword', $event.target.value)"
        >
        <select
          id="filter"
          aria-label="订单状态"
          :value="status"
          @change="$emit('update:status', $event.target.value)"
        >
          <option value="">全部状态</option>
          <option v-for="item in statuses" :key="item" :value="item">{{ item }}</option>
        </select>
        <small id="found">共 {{ filteredOrders.length }} 笔</small>
      </div>

      <div class="scroll">
        <table>
          <thead>
            <tr>
              <th>订单号 / 时间</th>
              <th>学生</th>
              <th>商家 / 餐品</th>
              <th>单价 × 份数</th>
              <th>金额</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody id="list">
            <tr v-for="order in filteredOrders" :key="order.order_id">
              <td>
                {{ order.order_id }}
                <small>{{ orderTime(order.order_time) }}</small>
              </td>
              <td>{{ order.student }}</td>
              <td>
                {{ order.merchant }}
                <small>{{ order.dish }} · {{ order.category }}</small>
              </td>
              <td>{{ money(order.price) }} × {{ order.quantity }}</td>
              <td>{{ money(order.amount) }}</td>
              <td><span class="badge" :class="order.status">{{ order.status }}</span></td>
              <td>
                <template v-if="order.status === '待处理'">
                  <button @click="$emit('edit', order)">编辑</button>
                  <button @click="$emit('change', order, '已完成')">完成</button>
                  <button @click="$emit('change', order, '已取消')">取消</button>
                </template>
                <template v-else-if="order.status === '已取消'">
                  <button @click="$emit('change', order, '删除')">删除</button>
                </template>
                <template v-else>—</template>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </article>
  </section>
</template>
