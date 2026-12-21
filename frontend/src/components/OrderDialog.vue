<script setup>
import { computed, reactive, ref } from "vue";
import { request } from "../api";
import { money } from "../format";

const props = defineProps({
  categories: { type: Array, default: () => [] },
  maxQuantity: { type: Number, default: null },
  maxPrice: { type: Number, default: null },
});

const emit = defineEmits(["saved", "notify"]);

const dialog = ref(null);
const editing = ref("");
const error = ref("");
const form = reactive({
  student: "",
  merchant: "",
  dish: "",
  category: "",
  price: "",
  quantity: "1",
});

const fields = ["student", "merchant", "dish", "category", "price", "quantity"];
const title = computed(() => (editing.value ? "编辑订单" : "新建订单"));
const preview = computed(() => "订单金额  " + money(form.price * form.quantity));

function open(order = null) {
  editing.value = order?.order_id ?? "";
  error.value = "";
  form.student = "";
  form.merchant = "";
  form.dish = "";
  form.category = props.categories[0] ?? "";
  form.price = "";
  form.quantity = "1";
  if (order) {
    for (const field of fields) form[field] = String(order[field] ?? "");
  }
  dialog.value.showModal();
}

function close() {
  dialog.value.close();
}

async function submit() {
  try {
    const body = JSON.stringify(form);
    if (editing.value) {
      await request("/api/orders/" + editing.value, "PUT", body);
    } else {
      await request("/api/orders", "POST", body);
    }
    close();
    emit("saved");
  } catch (err) {
    error.value = err.message;
  }
}

defineExpose({ open, close });
</script>

<template>
  <!-- 原生 dialog 同时用于新增和编辑，无需弹窗插件。 -->
  <dialog id="editor" ref="dialog">
    <form id="form" @submit.prevent="submit">
      <h2 id="formTitle">{{ title }}</h2>
      <div class="fields">
        <label>学生姓名<input v-model="form.student" name="student" maxlength="30" required></label>
        <label>商家<input v-model="form.merchant" name="merchant" maxlength="30" required></label>
        <label>餐品<input v-model="form.dish" name="dish" maxlength="30" required></label>
        <label>
          分类
          <select v-model="form.category" name="category" required>
            <option v-for="category in categories" :key="category" :value="category">
              {{ category }}
            </option>
          </select>
        </label>
        <label>
          单价（元）
          <input
            v-model="form.price"
            name="price"
            type="number"
            min="0.01"
            step="0.01"
            :max="maxPrice"
            required
          >
        </label>
        <label>
          份数
          <input
            v-model="form.quantity"
            name="quantity"
            type="number"
            min="1"
            :max="maxQuantity"
            required
          >
        </label>
      </div>
      <p id="preview">{{ preview }}</p>
      <p id="formError" role="alert">{{ error }}</p>
      <div class="actions">
        <button type="button" id="close" @click="close">返回</button>
        <button class="primary">保存订单</button>
      </div>
    </form>
  </dialog>
</template>
