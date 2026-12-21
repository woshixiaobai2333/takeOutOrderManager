<script setup>
import { ref } from "vue";
import { request } from "../api";
import UiIcon from "./UiIcon.vue";
import logo from "../assets/favicon.svg?no-inline";

const emit = defineEmits(["logged-in"]);
const isRegister = ref(false);
const name = ref("");
const password = ref("");
const showPassword = ref(false);
const submitting = ref(false);
const error = ref("");

function switchMode(register) {
  isRegister.value = register;
  error.value = "";
  password.value = "";
  showPassword.value = false;
}

async function submit() {
  if (submitting.value) return;
  error.value = "";
  if (!name.value.trim() || !password.value) {
    error.value = "请输入用户名和密码";
    return;
  }
  try {
    submitting.value = true;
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
  } finally {
    submitting.value = false;
  }
}
</script>

<template>
  <main class="login-page">
    <div class="campus">
      <div class="brand">
        <img :src="logo" alt="" width="32" height="32">
        校园食刻
        <span>外卖订单管理系统</span>
      </div>
      <!-- 照片单独按原许可使用，随前端打包，登录时不依赖外网。 -->
      <small class="photo-credit">
        <a
          href="https://commons.wikimedia.org/wiki/File:After_snow_-_International_Campus,_Zhejiang_University.png"
          target="_blank" rel="noreferrer"
          title="After snow – International Campus, Zhejiang University（已缩放、转为 WebP 并按屏幕裁切）"
        >摄影 Y Chen</a>
        · <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noreferrer">CC BY-SA 4.0</a>
      </small>
    </div>

    <form class="login-form" @submit.prevent="submit">
      <h1>{{ isRegister ? "注册新账号" : "登录账号" }}</h1>

      <label for="name">用户名</label>
      <input id="name" v-model="name" name="name" autocomplete="username" placeholder="请输入用户名">

      <label for="password">密码</label>
      <div class="password">
        <input
          id="password" v-model="password" name="password" :type="showPassword ? 'text' : 'password'"
          :autocomplete="isRegister ? 'new-password' : 'current-password'" placeholder="请输入密码"
        >
        <button
          type="button" class="icon-button"
          :aria-label="showPassword ? '隐藏密码' : '显示密码'" @click="showPassword = !showPassword"
        >
          <UiIcon :name="showPassword ? 'hidden' : 'eye'" width="19" height="19" />
        </button>
      </div>

      <p v-if="error" class="login-error" role="alert">{{ error }}</p>
      <button class="primary login-button" type="submit" :disabled="submitting">
        {{ isRegister ? "注册" : "登录" }}{{ submitting ? "中…" : "" }}
      </button>

      <p class="login-switch">
        {{ isRegister ? "已有账号？" : "还没有账号？" }}
        <button type="button" class="text-button" :disabled="submitting" @click="switchMode(!isRegister)">
          {{ isRegister ? "去登录" : "去注册" }}
        </button>
      </p>
    </form>
  </main>
</template>

<style scoped>
.login-page {
  display: grid;
  grid-template-columns: 56fr minmax(414px, 44fr);
  min-height: 100vh;
  min-height: 100svh;
}

.campus {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 46px clamp(24px, 4.2vw, 60px) 30px;
  background: #cedeeb url("../assets/campus.webp") center / cover;
}

.brand {
  font-size: 26px;
}

.brand img {
  filter: brightness(.4) saturate(.45);
}

.brand span {
  margin-left: 8px;
  padding-left: 18px;
  border-left: 1px solid #8191a3;
  font-size: 17px;
  font-weight: 500;
}

.photo-credit, .photo-credit a {
  color: #132537;
  font-size: 12px;
}

.login-form {
  width: min(350px, 100% - 48px);
  margin: auto;
  padding: 36px 0;
}

.login-form h1 {
  margin-bottom: 32px;
  font-size: 26px;
}

.login-form input {
  width: 100%;
  margin-top: 7px;
  padding: 11px 14px;
}

.login-form input + label {
  margin-top: 22px;
}

.password {
  position: relative;
}

#password {
  padding-right: 48px;
}

.password button {
  position: absolute;
  right: 7px;
  top: calc(50% - 12px);
}

.login-error {
  margin-top: 12px;
  color: var(--danger);
}

.login-button {
  width: 100%;
  margin-top: 30px;
  padding: 10px;
  font-size: 16px;
}

.login-switch {
  margin-top: 20px;
  text-align: center;
}

@media (max-width: 820px) {
  .login-page {
    grid-template-columns: 1fr;
    grid-template-rows: auto 1fr;
  }

  .campus {
    height: clamp(186px, 33svh, 300px);
    padding: 0;
  }

  .brand {
    padding: 14px 20px;
    gap: 7px;
    background: white;
    font-size: 20px;
  }

  .brand span {
    margin-left: 3px;
    padding-left: 10px;
    font-size: 14px;
  }

  .photo-credit {
    align-self: flex-end;
    padding: 1px 6px;
    background: rgb(255 255 255 / 85%);
  }

  .login-form {
    margin-top: min(4vh, 36px);
  }

  .login-form input {
    font-size: 16px;
  }
}

@media (max-width: 820px) and (max-height: 710px) {
  .login-form {
    margin-top: 0;
    padding: 24px 0;
  }

  .login-form h1 {
    margin-bottom: 18px;
  }
}
</style>
