// axios: 데이터 요청을 보내고 응답을 받기 위해 사용하는 자바스크립트 라이브러리
// HTTP 통신, Promise 기반(비동기 방식)이라 웹 개발에 중요
import axios from 'axios';

const api = axios.create({
    // 백엔드 서버 주소
    baseURL: 'http://127.0.0.1:8000',
})

export default api;