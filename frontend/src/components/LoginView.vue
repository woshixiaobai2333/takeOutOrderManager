<script setup>
import { ref } from "vue";
import { request } from "../api";

const emit = defineEmits(["logged-in"]);
const isRegister = ref(false);
const name = ref("");
const password = ref("");
const error = ref("");
const logo = import.meta.env.BASE_URL + "favicon.svg";

function switchMode(register) {
  isRegister.value = register;
  error.value = "";
  password.value = "";
}

async function submit() {
  error.value = "";
  if (!name.value.trim() || !password.value) {
    error.value = "请输入用户名和密码";
    return;
  }
  try {
    const url = isRegister.value ? "/api/register" : "/api/login";
    const user = await request(
      url,
      "POST",
      JSON.stringify({ name: name.value.trim(), password: password.value }),
    );
    emit("logged-in", user.name);
  } catch (err) {
    error.value = err.message;
    password.value = "";
  }
}
</script>

<template>
  <div class="login-page">
    <form class="login-card" @submit.prevent="submit">
      <img :src="logo" alt="" width="52" height="52">
      <h1>校园食刻</h1>
      <p class="subtitle">外卖订单管理系统</p>
      <p class="mode-title">{{ isRegister ? "注册新账号" : "登录账号" }}</p>

      <label for="name">用户名</label>
      <input id="name" v-model="name" name="name" autocomplete="username" placeholder="请输入用户名">

      <label for="password">密码</label>
      <input id="password" v-model="password" name="password" type="password" placeholder="请输入密码">

      <p v-if="error" class="login-error" role="alert">{{ error }}</p>
      <button class="login-button" type="submit">{{ isRegister ? "注册" : "登录" }}</button>

      <p class="login-switch">
        {{ isRegister ? "已有账号？" : "还没有账号？" }}
        <button type="button" @click="switchMode(!isRegister)">
          {{ isRegister ? "去登录" : "去注册" }}
        </button>
      </p>
    </form>
  </div>
</template>

<style scoped>
.login-page {
    display: grid;
    place-items: center;
    min-height: 100vh;
    padding: 16px;
}

.login-card {
    width: min(340px, 100%);
    padding: 32px 28px 24px;
    background: #fff;
    border: var(--border);
    border-radius: 12px;
}

.login-card img {
    display: block;
    margin: 0 auto 8px;
}

.login-card h1 {
    color: var(--green);
    text-align: center;
}

.subtitle {
    margin-bottom: 16px;
    color: var(--muted);
    font-size: 13px;
    text-align: center;
}

.mode-title {
    margin-bottom: 4px;
    color: #1d3029;
    font-weight: 600;
    text-align: center;
}

.login-card label {
    display: block;
    margin: 14px 0 4px;
    font-weight: 600;
}

.login-card input {
    width: 100%;
    padding: 10px 12px;
}

.login-error {
    margin-top: 12px;
    color: #b43c20;
}

.login-button {
    width: 100%;
    margin-top: 16px;
    padding: 10px;
    color: #fff;
    background: var(--green);
    border: 0;
}

.login-button:hover {
    background: #185c4d;
    text-decoration: none;
}

.login-switch {
    margin-top: 16px;
    color: var(--muted);
    font-size: 13px;
    text-align: center;
}

.login-switch button {
    padding: 0;
    border: 0;
    background: none;
    color: var(--green);
    font: inherit;
    font-weight: 600;
}
</style>
