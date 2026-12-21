<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { request } from "./api";
import DashboardView from "./components/DashboardView.vue";
import OrdersView from "./components/OrdersView.vue";
import CleaningView from "./components/CleaningView.vue";
import OrderDialog from "./components/OrderDialog.vue";
import LoginView from "./components/LoginView.vue";

const PAGES = ["dashboard", "orders", "cleaning"];
const logo = import.meta.env.BASE_URL + "favicon.svg";

const user = ref(null);
const orders = ref([]);
const stats = ref(null);
const analysis = ref(null);
const categories = ref([]);
const limits = ref({ max_quantity: null, max_price: null });
const connection = ref("连接中…");
const active = ref(currentPage());
const keyword = ref("");
const orderStatus = ref("");
const notice = ref("");
const editor = ref(null);
let noticeTimer;

const statuses = computed(() =>
  stats.value ? Object.keys(stats.value.counts) : [],
);

function currentPage() {
  const page = window.location.hash.slice(1);
  return PAGES.includes(page) ? page : "dashboard";
}

function syncPage() {
  if (!user.value) return;
  active.value = currentPage();
}

function clearWorkspace() {
  clearTimeout(noticeTimer);
  orders.value = [];
  stats.value = null;
  analysis.value = null;
  keyword.value = "";
  orderStatus.value = "";
  notice.value = "";
}

function notify(message) {
  if (!user.value) return;
  notice.value = message;
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => (notice.value = ""), 4000);
}

async function load() {
  if (!user.value) return;
  connection.value = "连接中…";
  try {
    const data = await request("/api/orders");
    if (!user.value) return;
    orders.value = data.rows;
    stats.value = data.stats;
    analysis.value = data.analysis;
    categories.value = data.categories;
    limits.value = {
      max_quantity: data.max_quantity,
      max_price: data.max_price,
    };
    connection.value = "数据库已连接";
  } catch (error) {
    if (!user.value) return;
    connection.value = "加载失败，请刷新";
    notify(error.message || "加载失败，请刷新");
  }
}

function loggedIn(name) {
  user.value = name;
  active.value = currentPage();
  load();
}

function logout() {
  clearWorkspace();
  user.value = null;
}

function openForm(order = null) {
  editor.value?.open(order);
}

async function change(order, status) {
  const question = `确认将订单 ${order.order_id} ${
    status === "删除" ? "删除？" : `设为${status}？`
  }`;
  if (!confirm(question)) return;

  try {
    const url = "/api/orders/" + order.order_id;
    if (status === "删除") await request(url, "DELETE");
    else await request(url + "?status=" + status, "PATCH");
    await load();
  } catch (error) {
    notify(error.message);
  }
}

async function saved() {
  keyword.value = "";
  orderStatus.value = "";
  await load();
  notify("订单已保存");
}

function showOrders(status) {
  keyword.value = "";
  orderStatus.value = status;
  active.value = "orders";
  if (window.location.hash !== "#orders") window.location.hash = "orders";
}

onMounted(() => {
  window.addEventListener("hashchange", syncPage);
});

onBeforeUnmount(() => {
  window.removeEventListener("hashchange", syncPage);
  clearTimeout(noticeTimer);
});
</script>

<template>
  <LoginView v-if="!user" @logged-in="loggedIn" />

  <div v-else class="app-layout">
    <aside>
      <a class="brand" href="#dashboard">
        <img :src="logo" alt="" width="44">
        <span>校园食刻<small>外卖订单分析与管理</small></span>
      </a>
      <nav>
        <a href="#dashboard" :class="{ active: active === 'dashboard' }">
          <svg viewBox="0 0 24 24">
            <path d="M3 3h7v10H3zM14 3h7v6h-7zM3 17h7v4H3zM14 13h7v8h-7z" />
          </svg>数据看板
        </a>
        <a href="#orders" :class="{ active: active === 'orders' }">
          <svg viewBox="0 0 24 24">
            <path d="M5 3h14v18l-3-2-4 2-4-2-3 2zM9 8h6M9 13h4" />
          </svg>订单管理
        </a>
        <a href="#cleaning" :class="{ active: active === 'cleaning' }">
          <svg viewBox="0 0 24 24">
            <path d="m10 3 2.3 5.7L18 11l-5.7 2.3L10 19l-2.3-5.7L2 11l5.7-2.3zM19 15v6m-3-3h6" />
          </svg>数据清洗
        </a>
      </nav>
      <div class="sidebar-footer">
        <span class="current-user">当前用户：{{ user }}</span>
        <button type="button" class="logout" @click="logout">退出登录</button>
        <small class="connection">{{ connection }}</small>
      </div>
    </aside>

    <main>
      <div id="notice" role="status" :hidden="!notice">{{ notice }}</div>

      <DashboardView
        v-if="active === 'dashboard'"
        :orders="orders"
        :stats="stats"
        :analysis="analysis"
        @new="openForm()"
        @pending="showOrders('待处理')"
        @all="showOrders('')"
      />

      <OrdersView
        v-else-if="active === 'orders'"
        :orders="orders"
        :statuses="statuses"
        v-model:keyword="keyword"
        v-model:status="orderStatus"
        @new="openForm()"
        @edit="openForm"
        @change="change"
      />

      <CleaningView
        v-else
        @imported="load"
        @notify="notify"
      />
    </main>

    <OrderDialog
      ref="editor"
      :categories="categories"
      :max-quantity="limits.max_quantity"
      :max-price="limits.max_price"
      @saved="saved"
      @notify="notify"
    />
  </div>
</template>
