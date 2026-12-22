<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import "vue-sonner/style.css";
import { toast, Toaster } from "vue-sonner";
import OrderSearch from "./components/OrderSearch.vue";
import { request } from "./api";
import DashboardView from "./components/DashboardView.vue";
import OrdersView from "./components/OrdersView.vue";
import AnalysisView from "./components/AnalysisView.vue";
import CleaningView from "./components/CleaningView.vue";
import OrderDialog from "./components/OrderDialog.vue";
import LoginView from "./components/LoginView.vue";
import UiIcon from "./components/UiIcon.vue";
// 让 Vite 按文件内容生成图标地址，避免改版后浏览器仍从固定地址读取旧图标。
import logo from "./assets/favicon.svg?no-inline";

const PAGES = {
  dashboard: "数据看板",
  orders: "订单管理",
  analysis: "消费分析",
  cleaning: "数据清洗",
};

const user = ref(null);
const orders = ref([]);
const stats = ref(null);
const analysis = ref(null);
const categories = ref([]);
const limits = ref({ max_quantity: null, max_price: null });
const connection = ref("连接中…");
const active = ref(currentPage());
const search = ref({ text: "", exact: false });
const orderStatus = ref("");
const editor = ref(null);

const statuses = computed(() =>
  stats.value ? Object.keys(stats.value.counts) : [],
);

function currentPage() {
  const page = window.location.hash.slice(1);
  return Object.hasOwn(PAGES, page) ? page : "dashboard";
}

function syncPage() {
  if (!user.value) return;
  active.value = currentPage();
  window.scrollTo(0, 0);
}

function clearWorkspace() {
  toast.dismiss();
  orders.value = [];
  stats.value = null;
  analysis.value = null;
  setSearch("");
  orderStatus.value = "";
}

function notify(message, type = "error") {
  if (!user.value) return;
  if (type === "success") toast.success(message);
  else toast.error(message);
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
  try {
    const url = "/api/orders/" + order.order_id;
    if (status === "删除") await request(url, "DELETE");
    else await request(url + "?status=" + status, "PATCH");
    notify(status === "删除" ? "订单已删除" : "订单" + status, "success");
    await load();
  } catch (error) {
    notify(error.message);
  }
}

async function saved() {
  setSearch("");
  orderStatus.value = "";
  notify("订单已保存", "success");
  await load();
}

// 点击具体的订单时精确匹配编号。手动输入或重置后恢复多字段模糊搜索。
function setSearch(text, exact = false) {
  search.value = { text, exact };
}

function showOrders(status, text = "", exact = false) {
  setSearch(text, exact);
  orderStatus.value = status;
  active.value = "orders";
  window.scrollTo(0, 0);
  if (window.location.hash !== "#orders") window.location.hash = "orders";
}

onMounted(() => {
  window.addEventListener("hashchange", syncPage);
});

onBeforeUnmount(() => {
  window.removeEventListener("hashchange", syncPage);
  toast.dismiss();
});
</script>

<template>
  <LoginView v-if="!user" @logged-in="loggedIn" />

  <template v-else>
    <div class="workspace">
      <header class="sidebar">
        <a class="brand" href="#dashboard">
          <img :src="logo" alt="" width="32" height="32">
          校园食刻
        </a>
        <OrderSearch
          :orders="orders"
          @search="showOrders('', $event)"
          @select="showOrders('', $event, true)"
        />
        <nav class="main-nav" aria-label="主导航">
          <a
            v-for="(label, page) in PAGES" :key="page"
            :href="'#' + page" :aria-current="active === page ? 'page' : undefined"
          >
            <UiIcon :name="page" width="19" height="19" />
            {{ label }}
          </a>
        </nav>
        <div class="account">
          <UiIcon name="user" width="20" height="20" />
          <span class="current-user" :title="'当前用户：' + user">
            <span>{{ user }}</span>
            <small class="connection" :class="{ online: connection === '数据库已连接' }">
              {{ connection }}
            </small>
          </span>
          <button type="button" class="icon-button logout" aria-label="退出登录" title="退出登录" @click="logout">
            <UiIcon name="logout" width="18" height="18" />
          </button>
        </div>
      </header>

      <main>
        <CleaningView v-if="active === 'cleaning'" @imported="load" @notify="notify" />
        <div v-else-if="!stats" class="empty" role="status">
          {{ connection }}
          <button v-if="connection !== '连接中…'" @click="load">重试</button>
        </div>
        <DashboardView
          v-else-if="active === 'dashboard'"
          :orders="orders"
          :stats="stats"
          @new="openForm()"
          @orders="showOrders"
          @select="showOrders('', $event, true)"
          @change="change"
        />
        <OrdersView
          v-else-if="active === 'orders'"
          :orders="orders"
          :statuses="statuses"
          :keyword="search.text"
          :exact="search.exact"
          @update:keyword="setSearch"
          v-model:status="orderStatus"
          @new="openForm()"
          @edit="openForm"
          @change="change"
        />
        <AnalysisView v-else :analysis="analysis" :sales="stats.sales" />
      </main>
    </div>

    <Toaster
      position="bottom-right" :duration="3600" :visible-toasts="3" close-button
      container-aria-label="操作提示" :toast-options="{ closeButtonAriaLabel: '关闭提示' }"
    />
    <OrderDialog
      ref="editor"
      :categories="categories"
      :max-quantity="limits.max_quantity"
      :max-price="limits.max_price"
      @saved="saved"
    />
  </template>
</template>
