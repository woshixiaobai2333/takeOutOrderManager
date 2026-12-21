<script setup>
import { computed, reactive, ref } from "vue";
import { request } from "../api";
import MoneyFlow from "./MoneyFlow.vue";
import {
  DrawerContent, DrawerDescription, DrawerHandle, DrawerOverlay, DrawerPortal, DrawerRoot, DrawerTitle,
} from "vaul-vue";
import UiIcon from "./UiIcon.vue";

const props = defineProps({
  categories: { type: Array, default: () => [] },
  maxQuantity: { type: Number, default: null },
  maxPrice: { type: Number, default: null },
});

const emit = defineEmits(["saved"]);

const visible = ref(false);
const direction = ref("right");
const saving = ref(false);
const studentInput = ref(null);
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
const preview = computed(() => form.price * form.quantity);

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
  // 每次打开时按可用宽度决定方向，输入时不因软键盘弹出而改变布局。
  direction.value = window.matchMedia("(max-width: 680px)").matches ? "bottom" : "right";
  visible.value = true;
}

function close() {
  visible.value = false;
}

async function submit() {
  if (saving.value) return;
  saving.value = true;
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
  } finally {
    saving.value = false;
  }
}

defineExpose({ open });
</script>

<template>
  <DrawerRoot v-model:open="visible" :direction="direction" :dismissible="!saving">
    <DrawerPortal>
      <DrawerOverlay class="overlay" />
      <DrawerContent
        id="editor" class="order-drawer"
        @open-auto-focus="direction === 'right' && studentInput?.focus()"
      >
        <DrawerHandle v-if="direction === 'bottom'" prevent-cycle />
        <div class="row drawer-heading">
          <DrawerTitle>{{ title }}</DrawerTitle>
          <button class="icon-button" :disabled="saving" aria-label="关闭订单表单" @click="close">
            <UiIcon name="close" />
          </button>
        </div>
        <DrawerDescription v-if="editing" class="order-id">订单号 {{ editing }}</DrawerDescription>
        <DrawerDescription v-else class="visually-hidden">填写学生、餐品和单价，保存为待处理订单。</DrawerDescription>
        <form id="form" data-vaul-no-drag @submit.prevent="submit">
          <div class="fields">
            <label>学生姓名<input ref="studentInput" v-model="form.student" name="student" maxlength="30" required></label>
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
          <p v-if="error" id="formError" role="alert">{{ error }}</p>
          <div class="row" id="preview" aria-live="polite">
            订单金额
            <MoneyFlow :value="preview" />
          </div>
          <div class="actions">
            <button type="button" id="close" :disabled="saving" @click="close">返回</button>
            <button class="primary" :disabled="saving">{{ saving ? "保存中…" : "保存订单" }}</button>
          </div>
        </form>
      </DrawerContent>
    </DrawerPortal>
  </DrawerRoot>
</template>

<style scoped>
.order-drawer {
  --inset: 26px;
  position: fixed;
  z-index: 11;
  bottom: 0;
  right: 0;
  width: min(460px, 100%);
  max-height: 94dvh;
  background: white;
  display: flex;
  flex-direction: column;
  box-shadow: 0 0 32px rgb(20 20 40 / 10%);
  outline: 0;
  animation-duration: 300ms;
}

.order-drawer[data-vaul-drawer-direction="right"] {
  top: 0;
  max-height: 100dvh;
}

.order-drawer[data-vaul-drawer-direction="bottom"] {
  --inset: 18px;
  width: 100%;
  border-radius: 14px 14px 0 0;
  padding-top: 12px;
}

.drawer-heading {
  padding: 16px var(--inset);
  cursor: grab;
  border-bottom: var(--line);
}

.drawer-heading h2 {
  font-size: 18px;
}

.order-id {
  padding: 16px var(--inset) 0;
  font-size: 13px;
  overflow-wrap: anywhere;
}

#form {
  overflow: auto;
  overscroll-behavior: contain;
  padding: 22px var(--inset) max(22px, env(safe-area-inset-bottom));
}

.fields {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

input, select {
  display: block;
  width: 100%;
  margin-top: 6px;
  font-weight: 400;
}

@media (min-width: 681px) and (min-height: 680px) {
  .fields label:first-child, .fields label:nth-child(2) {
    grid-column: 1 / -1;
  }
}

@media (max-width: 480px) {
  input, select {
    padding-inline: 8px;
  }
}

.actions {
  justify-content: flex-end;
}

#preview {
  margin: 24px 0;
  border-top: var(--line);
  padding-top: 18px;
  font-weight: 500;
}

#preview .money {
  font-size: 23px;
  font-weight: 600;
}

#formError {
  padding-top: 16px;
  color: var(--danger);
}
</style>
